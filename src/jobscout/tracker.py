"""
SQLite Database Storage for JobScout Application Pipeline.

Tracks companies applied to, roles, ATS match scores, statuses, and interview stages.
"""

import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from jobscout.models import ApplicationRecord

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "jobscout.db"


def get_db_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    """Initializes the database schema if not already present."""
    conn = get_db_connection(db_path)
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id TEXT PRIMARY KEY,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                job_url TEXT,
                ats_score REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Applied',
                tailored_resume_path TEXT,
                applied_at TEXT NOT NULL,
                notes TEXT DEFAULT ''
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS interviews (
                id TEXT PRIMARY KEY,
                application_id TEXT NOT NULL,
                stage_name TEXT NOT NULL,
                scheduled_at TEXT NOT NULL,
                notes TEXT DEFAULT '',
                FOREIGN KEY (application_id) REFERENCES applications(id)
            );
            """
        )
    conn.close()


def save_application_record(
    company: str,
    role: str,
    ats_score: float,
    job_url: Optional[str] = None,
    tailored_resume_path: Optional[str] = None,
    notes: Optional[str] = "",
    status: str = "Applied",
    db_path: Optional[Path] = None,
) -> ApplicationRecord:
    """Saves a new job application record or updates existing if duplicate."""
    init_db(db_path)
    app_id = f"APP-{uuid.uuid4().hex[:8].upper()}"
    now_iso = datetime.now().isoformat()

    conn = get_db_connection(db_path)
    with conn:
        conn.execute(
            """
            INSERT INTO applications (id, company, role, job_url, ats_score, status, tailored_resume_path, applied_at, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (app_id, company, role, job_url, ats_score, status, tailored_resume_path, now_iso, notes or ""),
        )
    conn.close()

    return ApplicationRecord(
        id=app_id,
        company=company,
        role=role,
        job_url=job_url,
        ats_score=ats_score,
        status=status,
        tailored_resume_path=tailored_resume_path,
        applied_at=now_iso,
        notes=notes,
    )


def list_application_records(
    status_filter: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> List[ApplicationRecord]:
    """Retrieves all tracked applications with optional status filter."""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    if status_filter:
        cursor.execute("SELECT * FROM applications WHERE status = ? ORDER BY applied_at DESC", (status_filter,))
    else:
        cursor.execute("SELECT * FROM applications ORDER BY applied_at DESC")

    rows = cursor.fetchall()
    conn.close()

    return [
        ApplicationRecord(
            id=r["id"],
            company=r["company"],
            role=r["role"],
            job_url=r["job_url"],
            ats_score=r["ats_score"],
            status=r["status"],
            tailored_resume_path=r["tailored_resume_path"],
            applied_at=r["applied_at"],
            notes=r["notes"],
        )
        for r in rows
    ]


def update_application_status(
    app_id: str,
    new_status: str,
    db_path: Optional[Path] = None,
) -> bool:
    """Updates the pipeline status of an existing application record."""
    init_db(db_path)
    conn = get_db_connection(db_path)
    with conn:
        cursor = conn.execute(
            "UPDATE applications SET status = ? WHERE id = ?",
            (new_status, app_id),
        )
        updated = cursor.rowcount > 0
    conn.close()
    return updated


def get_pipeline_statistics(db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Computes summary statistics across all job application stages."""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as total, AVG(ats_score) as avg_score FROM applications")
    total_row = cursor.fetchone()
    total_apps = total_row["total"] if total_row else 0
    avg_score = round(total_row["avg_score"] or 0.0, 1) if total_row else 0.0

    cursor.execute("SELECT status, COUNT(*) as count FROM applications GROUP BY status")
    status_counts = {r["status"]: r["count"] for r in cursor.fetchall()}
    conn.close()

    breakdown = {
        "Applied": status_counts.get("Applied", 0),
        "Screening": status_counts.get("Screening", 0),
        "Interview": status_counts.get("Interview", 0),
        "Interviewing": status_counts.get("Interviewing", 0),
        "Offer": status_counts.get("Offer", 0),
        "Rejected": status_counts.get("Rejected", 0),
    }

    return {
        "total_applications": total_apps,
        "average_ats_score": avg_score,
        "by_status": breakdown,
        "status_breakdown": breakdown,
    }
