#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
warmup.py — Session warmup ritual.
Every session starts with 2–3 review questions from previous material.
No exceptions. This module decides what those questions are.
"""

import logging
from datetime import datetime

from learning.scheduler import get_warmup_set, update_after_review, add_to_queue
from interaction.quiz_engine import get_progression
from memory.memory import load_subject
from memory.session_manager import list_sessions

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Build warmup
# ---------------------------------------------------------------------------

def build_warmup(subject: str, count: int = 3) -> dict:
    """
    Create a warmup session dict.
    Selects concepts from SR queue + lowest mastery concepts as backup.
    Never returns empty concepts_selected if subject has any concepts.
    """
    selected = get_warmup_set(subject, count)

    # If still short, pull lowest mastery concepts
    if len(selected) < count:
        try:
            data = load_subject(subject)
            existing = set(selected)
            extras = sorted(
                [(name, c.get("mastery_score", 0.0))
                 for name, c in data.get("concepts", {}).items()
                 if name not in existing],
                key=lambda x: x[1]
            )
            for name, _ in extras:
                if len(selected) >= count:
                    break
                selected.append(name)
        except Exception as e:
            log.warning("build_warmup fill failed: %s", e)

    return {
        "subject": subject,
        "date": datetime.now().isoformat(),
        "concepts_selected": selected,
        "questions_given": 0,
        "correct": 0,
        "skipped": 0,
        "completed": False,
        "forced_skip": False,
    }


def get_warmup_questions(warmup: dict) -> list:
    """
    Return one question scaffold per concept in warmup.
    Uses first scaffold from get_progression() at current mastery score.
    """
    subject = warmup["subject"]
    questions = []
    try:
        data = load_subject(subject)
        for concept in warmup["concepts_selected"]:
            c = data.get("concepts", {}).get(concept, {})
            score = c.get("mastery_score", 0.0)
            progression = get_progression(concept, score)
            if progression:
                questions.append(progression[0])
    except Exception as e:
        log.warning("get_warmup_questions failed: %s", e)
    return questions


# ---------------------------------------------------------------------------
# Record answers
# ---------------------------------------------------------------------------

def record_warmup_answer(warmup: dict, concept: str, score: float) -> dict:
    """Update warmup counters and SR scheduler after an answer."""
    warmup["questions_given"] = warmup.get("questions_given", 0) + 1
    if score >= 0.7:
        warmup["correct"] = warmup.get("correct", 0) + 1
    try:
        update_after_review(warmup["subject"], concept, score)
    except Exception as e:
        log.warning("record_warmup_answer SR update failed: %s", e)
    return warmup


def skip_warmup(warmup: dict) -> dict:
    """User skipped warmup. Log it, re-queue all skipped concepts, warn."""
    warmup["forced_skip"] = True
    warmup["completed"] = True
    warmup["skip_warning"] = (
        "Warmup skipped. All selected concepts have been added back to your "
        "review queue and will appear at the start of your next session."
    )
    # Re-queue skipped concepts
    for concept in warmup.get("concepts_selected", []):
        try:
            add_to_queue(warmup["subject"], concept)
        except Exception:
            pass
    return warmup


def complete_warmup(warmup: dict) -> dict:
    """Mark warmup as completed."""
    warmup["completed"] = True
    return warmup


# ---------------------------------------------------------------------------
# Warmup gate
# ---------------------------------------------------------------------------

def warmup_required(subject: str) -> bool:
    """
    Return True if warmup is required for this session.
    Always required from session 2 onwards, or if concepts are due.
    """
    from learning.scheduler import get_due_today
    sessions = list_sessions(subject)
    if len(sessions) == 0:
        return False  # First ever session — no prior material
    due = get_due_today(subject)
    return True  # Always required after first session


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def get_warmup_summary(warmup: dict) -> str:
    """Return one-line warmup summary string."""
    correct = warmup.get("correct", 0)
    total = warmup.get("questions_given", len(warmup.get("concepts_selected", [])))
    concepts = ", ".join(warmup.get("concepts_selected", []))
    if warmup.get("forced_skip"):
        return f"Warmup skipped. Concepts re-queued: {concepts}."
    return f"Warmup: {correct}/{total} correct. Reviewed: {concepts}."
