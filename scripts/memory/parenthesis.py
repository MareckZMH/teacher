#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
parenthesis.py — Parenthesis mode: open a teaching bracket mid-task,
learn something, close it, return to exactly where you were.
"""

import json
import tempfile
import logging
from datetime import datetime
from pathlib import Path

from memory.memory import get_teacher_dir, ensure_dirs

log = logging.getLogger(__name__)

STATE_FILE = get_teacher_dir() / "parenthesis_state.json"

_DEFAULT_STATE = {
    "active": False,
    "opened_at": None,
    "pre_lesson_context": None,
    "lesson_concept": None,
    "lesson_subject": None,
    "session_id": None
}


# ---------------------------------------------------------------------------
# Internal helpers — atomic write
# ---------------------------------------------------------------------------

def _write_state(state: dict) -> None:
    ensure_dirs()
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE_FILE)  # atomic rename


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_state() -> dict:
    """Read parenthesis_state.json. Returns default inactive state if missing or corrupt."""
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(_DEFAULT_STATE)


def is_active() -> bool:
    """Return True if a parenthesis is currently open."""
    return get_state().get("active", False)


def open_parenthesis(context_description: str, task_summary: str,
                     last_message: str, concept: str, subject: str,
                     files_in_focus: list | None = None) -> dict:
    """Open a teaching bracket. Saves current work context for later restoration."""
    state = {
        "active": True,
        "opened_at": datetime.now().isoformat(),
        "pre_lesson_context": {
            "description": context_description,
            "files_in_focus": files_in_focus or [],
            "task_summary": task_summary,
            "last_user_message": last_message
        },
        "lesson_concept": concept,
        "lesson_subject": subject,
        "session_id": None
    }
    _write_state(state)
    return state


def close_parenthesis() -> dict | None:
    """Close the teaching bracket. Returns pre_lesson_context for CLI restoration."""
    state = get_state()
    if not state.get("active"):
        return None
    context = state.get("pre_lesson_context")
    state["active"] = False
    _write_state(state)
    return context


def get_return_context() -> dict | None:
    """Return pre_lesson_context if a parenthesis is active, else None."""
    state = get_state()
    if state.get("active"):
        return state.get("pre_lesson_context")
    return None
