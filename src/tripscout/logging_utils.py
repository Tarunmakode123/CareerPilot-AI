"""
Structured JSONL tool-call and workflow logging utility for TripScout.

Records all agent node transitions, tool invocations (name, arguments, duration, success/failure),
and errors to a JSONL log file for full auditability and live visualization in the Streamlit Agent Trace tab.
"""

import os
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from tripscout.config import LOG_FILE_PATH


def ensure_log_dir() -> Path:
    """Ensures that the directory for the log file exists."""
    log_path = Path(LOG_FILE_PATH)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    return log_path


def log_event(
    step_name: str,
    tool_name: str,
    arguments: Dict[str, Any],
    duration_ms: float,
    success: bool,
    result_summary: str = "",
    error_message: str = "",
) -> Dict[str, Any]:
    """
    Appends a structured event/tool-call entry to the JSONL log file.
    """
    log_path = ensure_log_dir()
    
    # Sanitize arguments (strip potential secrets if present)
    safe_args = {}
    for k, v in arguments.items():
        if "key" in k.lower() or "secret" in k.lower() or "token" in k.lower():
            safe_args[k] = "***REDACTED***"
        else:
            safe_args[k] = v

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "step_name": step_name,
        "tool_name": tool_name,
        "arguments": safe_args,
        "duration_ms": round(duration_ms, 2),
        "success": success,
        "result_summary": str(result_summary)[:300],
        "error_message": str(error_message)[:300] if error_message else None,
    }

    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\n")
    except Exception as e:
        # Avoid crashing workflow on logging failures
        print(f"Warning: Failed to write to JSONL log: {e}")

    return record


def read_tool_logs(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Reads the most recent log entries from the JSONL log file.
    """
    log_path = Path(LOG_FILE_PATH)
    if not log_path.exists():
        return []

    records: List[Dict[str, Any]] = []
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            for line in f:
                clean_line = line.strip()
                if clean_line:
                    try:
                        records.append(json.loads(clean_line))
                    except json.JSONDecodeError:
                        continue
    except Exception as e:
        print(f"Warning: Failed to read JSONL log: {e}")

    return records[-limit:]


def clear_tool_logs() -> None:
    """Clears the tool call log file."""
    log_path = Path(LOG_FILE_PATH)
    if log_path.exists():
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("")
        except Exception:
            pass
