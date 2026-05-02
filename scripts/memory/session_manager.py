#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
session_manager.py — Individual teaching session log management.
A session is one continuous teaching interaction with a start, end, and full event log.
"""

import json
import uuid
import logging
from datetime import datetime
from pathlib import Path

from memory.memory import get_teacher_dir, ensure_dirs, load_subject, save_subject

log = logging.getLogger(__name__)

SESSIONS_DIR = get_teacher_dir() / "sessions"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _session_path(session_id: str, subject: str, date_str: str) -> Path:
    return SESSIONS_DIR / f"{subject}_{date_str}_{session_id}.json"


def _write_session(session: dict) -> None:
    ensure_dirs()
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    date_str = session["date"][:10]
    path = _session_path(session["session_id"], session["subject"], date_str)
    path.write_text(json.dumps(session, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Session lifecycle
# ---------------------------------------------------------------------------

def open_session(subject: str, mode: str = "full") -> dict:
    """Create a new session dict. Does NOT save to disk yet."""
    now = datetime.now().isoformat()
    return {
        "session_id": uuid.uuid4().hex[:8],
        "subject": subject,
        "date": now,
        "mode": mode,
        "duration_minutes": -1,
        "concepts_covered": [],
        "questions_asked": 0,
        "correct_answers": 0,
        "wrong_answers": 0,
        "avoided_answers": 0,
        "feynman_done": False,
        "warmup_done": False,
        "events": [],
        "opened_at": now,
        "closed_at": None,
        "summary": None
    }


def log_event(session: dict, event_type: str, concept: str,
              content: str, score: float | None = None) -> dict:
    """Append an event to session['events'] and update counters."""
    event = {
        "type": event_type,
        "timestamp": datetime.now().isoformat(),
        "concept": concept,
        "content": content,
        "score": score
    }
    session["events"].append(event)

    if event_type == "question":
        session["questions_asked"] += 1
    elif event_type == "answer" and score is not None:
        if score >= 0.7:
            session["correct_answers"] += 1
        else:
            session["wrong_answers"] += 1
    elif event_type == "shortcut_attempt":
        session["avoided_answers"] += 1

    if concept and concept not in session["concepts_covered"]:
        session["concepts_covered"].append(concept)

    return session


def close_session(session: dict, summary: str = "") -> dict:
    """Finalize session: set closed_at, calculate duration, save to disk."""
    now = datetime.now()
    session["closed_at"] = now.isoformat()
    session["summary"] = summary

    try:
        opened = datetime.fromisoformat(session["opened_at"])
        delta = now - opened
        session["duration_minutes"] = max(1, int(delta.total_seconds() / 60))
    except Exception:
        session["duration_minutes"] = -1

    _write_session(session)

    # Update subject last_studied
    try:
        data = load_subject(session["subject"])
        data["last_studied"] = now.isoformat()
        save_subject(session["subject"], data)
    except Exception as e:
        log.warning("Could not update last_studied: %s", e)

    return session


# ---------------------------------------------------------------------------
# Session retrieval
# ---------------------------------------------------------------------------

def load_session(session_id: str) -> dict | None:
    """Search sessions/ for a file containing session_id. Returns dict or None."""
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    for path in SESSIONS_DIR.glob("*.json"):
        if session_id in path.name:
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
    return None


def list_sessions(subject: str | None = None) -> list:
    """Return list of all session dicts, optionally filtered by subject.
    Sorted by date descending (newest first). Corrupt files are skipped."""
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    sessions = []
    for path in SESSIONS_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if subject is None or data.get("subject") == subject:
                sessions.append(data)
        except Exception:
            continue
    sessions.sort(key=lambda s: s.get("date", ""), reverse=True)
    return sessions


def get_last_session(subject: str) -> dict | None:
    """Return the most recent session for a subject, or None."""
    sessions = list_sessions(subject)
    return sessions[0] if sessions else None
