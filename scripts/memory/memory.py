#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
memory.py — Central memory layer for the teacher skill.
Handles all read/write of persistent JSON data under ~/.gemini/teacher/
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from users.user_manager import get_user_data_dir

# get_teacher_dir() is now dynamic via get_user_data_dir()
def get_teacher_dir() -> Path:
    return get_user_data_dir()

TEACHER_DIR = get_teacher_dir()

logging.basicConfig(level=logging.WARNING)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Directory bootstrap
# ---------------------------------------------------------------------------

def ensure_dirs() -> None:
    """Create all subdirectories if they don't exist."""
    teacher_dir = get_teacher_dir()
    for sub in ["", "sessions", "subjects", "books", "courses", "homework", "concept_graphs", "reminders", "plugins", "portfolio"]:
        (teacher_dir / sub).mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _read(path: Path, default: dict) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        log.warning("Corrupt JSON at %s — returning default.", path)
        return default


def _write(path: Path, data: dict) -> None:
    ensure_dirs()
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _slug(subject: str) -> str:
    """Normalize subject name: lowercase, spaces → hyphens."""
    return subject.strip().lower().replace(" ", "-")


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------

def load_profile() -> dict:
    """Read profile.json. Returns empty default dict if file doesn't exist."""
    default = {
        "name": "",
        "preferred_language": "en",
        "learning_style": "",
        "pace": "normal",
        "first_session": None,
        "total_sessions": 0,
        "subjects_studied": []
    }
    return _read(get_teacher_dir() / "profile.json", default)


def save_profile(profile: dict) -> None:
    """Write profile.json."""
    _write(get_teacher_dir() / "profile.json", profile)


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------

def load_subject(subject: str) -> dict:
    """Read subjects/<subject>.json. Returns empty default if not found."""
    path = get_teacher_dir() / "subjects" / f"{_slug(subject)}.json"
    default = {
        "subject": _slug(subject),
        "created": datetime.now().isoformat(),
        "last_studied": None,
        "curriculum": [],
        "concepts": {}
    }
    return _read(path, default)


def save_subject(subject: str, data: dict) -> None:
    """Write subjects/<subject>.json."""
    path = get_teacher_dir() / "subjects" / f"{_slug(subject)}.json"
    _write(path, data)


def list_subjects() -> list:
    """Return list of all subject names from subjects/ directory."""
    subjects_dir = get_teacher_dir() / "subjects"
    if not subjects_dir.exists():
        return []
    return [p.stem for p in subjects_dir.glob("*.json")]


def subject_exists(subject: str) -> bool:
    """Return True if subjects/<subject>.json exists."""
    return (get_teacher_dir() / "subjects" / f"{_slug(subject)}.json").exists()


# ---------------------------------------------------------------------------
# Concepts
# ---------------------------------------------------------------------------

def _default_concept() -> dict:
    return {
        "status": "unknown",
        "mastery_score": 0.0,
        "attempts": 0,
        "correct": 0,
        "last_seen": None,
        "last_score": None,
        "weak": False,
        "avoided": False,
        "notes": ""
    }


def get_concept(subject: str, concept: str) -> dict | None:
    """Return concept dict from subject data or None if not found."""
    data = load_subject(subject)
    return data["concepts"].get(concept)


def update_concept(subject: str, concept: str, updates: dict) -> None:
    """Load subject, merge updates into concept dict, save.
    Creates concept entry with defaults if it doesn't exist."""
    data = load_subject(subject)
    existing = data["concepts"].get(concept, _default_concept())
    existing.update(updates)
    data["concepts"][concept] = existing
    save_subject(subject, data)


# ---------------------------------------------------------------------------
# Spaced repetition queue
# ---------------------------------------------------------------------------

def load_sr_queue() -> dict:
    """Read spaced_repetition.json. Returns {"queue": []} if not found."""
    return _read(get_teacher_dir() / "spaced_repetition.json", {"queue": []})


def save_sr_queue(data: dict) -> None:
    """Write spaced_repetition.json."""
    _write(get_teacher_dir() / "spaced_repetition.json", data)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    ensure_dirs()
    print("Memory initialized.")
