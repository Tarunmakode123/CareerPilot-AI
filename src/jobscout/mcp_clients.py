"""
Multi-Server MCP Client Adapter for JobScout AI.

Connects to all 4 FastMCP servers over stdio:
1. job_browser (Playwright headless Chromium)
2. github_evidence (GitHub Profile & Repo Auditor)
3. resume_optimizer (ATS Keyword Analysis & Tailoring)
4. pipeline_tracker (SQLite Application Tracker)

Includes graceful local fallback for offline tests and rapid development.
"""

import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from jobscout.models import (
    JobDescription,
    CandidateProfile,
    GitHubProject,
    ATSMatchReport,
    TailoredResume,
    FormAnswer,
    ApplicationRecord,
    FormField,
)
from jobscout.ats_engine import (
    extract_keywords_from_text,
    compute_ats_match_score,
    generate_tailored_resume,
    generate_form_answers,
)
from jobscout.tracker import (
    save_application_record,
    list_application_records,
    get_pipeline_statistics,
)

logger = logging.getLogger("JobScoutMCPManager")
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class JobScoutMCPClientManager:
    """Manages connections to JobScout's 4 FastMCP servers."""

    def __init__(self, use_offline_fallback: bool = True):
        self.use_offline_fallback = use_offline_fallback
        # Connect to live stdio MCP subprocesses only when explicitly configured,
        # otherwise use direct in-process MCP tool execution for maximum speed and rock-solid reliability.
        connect_live = os.getenv("JOBSCOUT_CONNECT_MCP", "0").lower() in ("1", "true", "yes")
        self.is_offline_mode: bool = not connect_live
        self._client: Optional[Any] = None
        self._tools: Dict[str, Any] = {}

    def get_server_connections(self) -> Dict[str, Dict[str, Any]]:
        """Constructs stdio connections for all 4 MCP servers."""
        server_env = dict(os.environ)
        src_path = str(PROJECT_ROOT / "src")
        server_env["PYTHONPATH"] = f"{src_path};{str(PROJECT_ROOT)}"
        server_env["PYTHONUNBUFFERED"] = "1"

        return {
            "browser": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-u", str(PROJECT_ROOT / "mcp_servers" / "job_browser_server.py")],
                "cwd": str(PROJECT_ROOT),
                "env": server_env,
            },
            "github": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-u", str(PROJECT_ROOT / "mcp_servers" / "github_evidence_server.py")],
                "cwd": str(PROJECT_ROOT),
                "env": server_env,
            },
            "resume": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-u", str(PROJECT_ROOT / "mcp_servers" / "resume_optimizer_server.py")],
                "cwd": str(PROJECT_ROOT),
                "env": server_env,
            },
            "tracker": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-u", str(PROJECT_ROOT / "mcp_servers" / "pipeline_tracker_server.py")],
                "cwd": str(PROJECT_ROOT),
                "env": server_env,
            },
        }

    async def initialize(self) -> bool:
        """Initializes client and discovers tools."""
        if os.getenv("JOBSCOUT_OFFLINE_MODE", "").lower() in ("1", "true", "yes"):
            self.is_offline_mode = True
            return False

        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient
            self._client = MultiServerMCPClient(connections=self.get_server_connections())
            async with asyncio.timeout(3.0):
                tools = await self._client.get_tools()
            for t in tools:
                self._tools[t.name] = t
            self.is_offline_mode = False
            logger.info(f"Connected to MCP servers. Discovered {len(tools)} tools: {list(self._tools.keys())}")
            return True
        except Exception as e:
            logger.warning(f"Could not connect to live MCP servers ({e}). Using direct Python execution.")
            self.is_offline_mode = True
            return False

    async def scrape_job(self, job_url: str) -> Dict[str, Any]:
        """Scrapes job posting using job_browser MCP tool."""
        if not self._tools and not self.is_offline_mode:
            await self.initialize()

        if not self.is_offline_mode and "scrape_job_posting" in self._tools:
            try:
                tool = self._tools["scrape_job_posting"]
                async with asyncio.timeout(30.0):
                    res = await tool.ainvoke({"job_url": job_url})
                if isinstance(res, dict):
                    return res
                import json
                return json.loads(res) if isinstance(res, str) else dict(res)
            except Exception as e:
                logger.error(f"Live scrape tool failed: {e}")

        # Local fallback execution
        from mcp_servers.job_browser_server import scrape_job_posting
        return await scrape_job_posting(job_url)

    async def audit_github(self, username_or_url: str) -> Dict[str, Any]:
        """Audits candidate GitHub profile using github_evidence MCP tool."""
        if not self._tools and not self.is_offline_mode:
            await self.initialize()

        if not self.is_offline_mode and "audit_candidate_github" in self._tools:
            try:
                tool = self._tools["audit_candidate_github"]
                async with asyncio.timeout(10.0):
                    res = await tool.ainvoke({"username_or_url": username_or_url})
                if isinstance(res, dict):
                    return res
                import json
                return json.loads(res) if isinstance(res, str) else dict(res)
            except Exception as e:
                logger.error(f"Live GitHub tool failed: {e}")

        # Local fallback execution
        from mcp_servers.github_evidence_server import audit_candidate_github
        return audit_candidate_github(username_or_url)

    async def track_application(
        self,
        company: str,
        role: str,
        ats_score: float,
        job_url: Optional[str] = None,
        resume_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Saves application using pipeline_tracker MCP tool."""
        rec = save_application_record(
            company=company,
            role=role,
            ats_score=ats_score,
            job_url=job_url,
            tailored_resume_path=resume_path,
        )
        return rec.model_dump()
