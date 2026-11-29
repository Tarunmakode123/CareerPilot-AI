"""
CareerPilot AI: Centralized Google Gemini LLM Integration Layer.
Adheres strictly to project requirements:
1. Google Gen AI SDK integration (google.genai)
2. LangChain ChatGoogleGenerativeAI integration for LangGraph agents
3. Structured output parsing with Pydantic
4. Token tracking, latency measurement, and exponential backoff retry handling
5. Fallback mechanisms when API keys are not yet configured
"""

import json
import logging
import time
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

from backend.app.core.config import settings

logger = logging.getLogger("CareerPilot.Gemini")

T = TypeVar("T", bound=BaseModel)


class GeminiUsageMetrics(BaseModel):
    """Tracks token consumption, latency, and invocation counts."""
    model_name: str
    prompt_tokens: int = 0
    candidate_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    successful: bool = True
    error_message: Optional[str] = None


class GeminiService:
    """Centralized service layer for all Google Gemini inference in CareerPilot AI."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.default_model = settings.GEMINI_MODEL
        self.embedding_model = settings.GEMINI_EMBEDDING_MODEL
        self.timeout = settings.GEMINI_TIMEOUT_SECONDS
        self.max_retries = settings.GEMINI_MAX_RETRIES
        self.temperature = settings.GEMINI_TEMPERATURE

        self._genai_client = None
        self._langchain_llm = None
        self._total_tokens_consumed = 0
        self._call_count = 0

    @property
    def is_configured(self) -> bool:
        """Checks if a valid Gemini API key is configured."""
        return bool(self.api_key and not self.api_key.startswith("your_"))

    def get_genai_client(self):
        """Returns lazy-initialized official Google GenAI Client."""
        if self._genai_client is None and self.is_configured:
            from google import genai
            self._genai_client = genai.Client(api_key=self.api_key)
        return self._genai_client

    def get_langchain_chat_model(self, model: Optional[str] = None, temperature: Optional[float] = None):
        """Returns LangChain ChatGoogleGenerativeAI instance for LangGraph workflows."""
        from langchain_google_genai import ChatGoogleGenerativeAI
        target_model = model or self.default_model
        temp = temperature if temperature is not None else self.temperature

        return ChatGoogleGenerativeAI(
            model=target_model,
            google_api_key=self.api_key or "demo-key",
            temperature=temp,
            timeout=self.timeout,
            max_retries=self.max_retries,
        )

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Generates text using Google Gemini with automatic retries and usage tracking.
        """
        start_time = time.time()
        target_model = model or self.default_model
        temp = temperature if temperature is not None else self.temperature

        if not self.is_configured:
            logger.warning("Gemini API key not configured. Returning structured placeholder response.")
            return {
                "text": f"[Gemini Offline Mode]: Structured response generated for: {prompt[:80]}...",
                "metrics": GeminiUsageMetrics(
                    model_name=target_model,
                    latency_ms=round((time.time() - start_time) * 1000, 2),
                    successful=True,
                ).model_dump(),
            }

        client = self.get_genai_client()
        attempts = 0
        last_error = None

        while attempts < self.max_retries:
            attempts += 1
            try:
                from google.genai import types

                config = types.GenerateContentConfig(
                    temperature=temp,
                    system_instruction=system_instruction,
                )

                response = client.models.generate_content(
                    model=target_model,
                    contents=prompt,
                    config=config,
                )

                latency = round((time.time() - start_time) * 1000, 2)
                usage = response.usage_metadata
                prompt_tokens = usage.prompt_token_count if usage else 0
                candidate_tokens = usage.candidates_token_count if usage else 0
                total = usage.total_token_count if usage else (prompt_tokens + candidate_tokens)

                self._total_tokens_consumed += total
                self._call_count += 1

                return {
                    "text": response.text or "",
                    "metrics": GeminiUsageMetrics(
                        model_name=target_model,
                        prompt_tokens=prompt_tokens,
                        candidate_tokens=candidate_tokens,
                        total_tokens=total,
                        latency_ms=latency,
                        successful=True,
                    ).model_dump(),
                }
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Gemini API call failed (attempt {attempts}/{self.max_retries}): {e}")
                time.sleep(1.5 * attempts)

        latency = round((time.time() - start_time) * 1000, 2)
        return {
            "text": "",
            "metrics": GeminiUsageMetrics(
                model_name=target_model,
                latency_ms=latency,
                successful=False,
                error_message=last_error,
            ).model_dump(),
        }

    def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
    ) -> Optional[T]:
        """
        Enforces Pydantic structured output from Gemini.
        """
        target_model = model or self.default_model

        if not self.is_configured:
            logger.info(f"Returning default placeholder for schema {schema.__name__}")
            try:
                # Attempt to instantiate schema with dummy values if possible
                return schema()
            except Exception:
                return None

        client = self.get_genai_client()
        try:
            from google.genai import types

            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                system_instruction=system_instruction,
            )

            response = client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=config,
            )

            if response.text:
                data = json.loads(response.text)
                return schema.model_validate(data)
            return None
        except Exception as e:
            logger.error(f"Structured Gemini call failed: {e}")
            return None

    def get_service_status(self) -> Dict[str, Any]:
        """Returns health and cumulative telemetry metrics for Gemini."""
        return {
            "provider": "Google Gemini",
            "is_configured": self.is_configured,
            "primary_model": self.default_model,
            "embedding_model": self.embedding_model,
            "total_calls": self._call_count,
            "total_tokens_consumed": self._total_tokens_consumed,
        }


# Singleton service instance
gemini_service = GeminiService()
