#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
progress_tracker.py — Tracks learning progress across sessions.
Sits between session_manager (raw events) and mastery_model (scoring).
Processes session evidence → updates concept map → feeds SR scheduler.
"""

import logging
from datetime import datetime

from memory.memory import (load_subject, save_subject,
                           update_concept, get_concept)
from learning.mastery_model import (update_mastery, needs_review,
                                    get_mastery_summary)
from learning.scheduler import add_to_queue, update_after_review

log = logging.getLogger(__name__)

_DEFAULT_CONCEPT = {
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


# ---------------------------------------------------------------------------
# Core write path
# ---------------------------------------------------------------------------

def record_attempt(subject: str, concept: str, score: float,
                   event_type: str = "answer") -> dict:
    """
    Main write path. Called after every scored interaction.
    1. Load concept → 2. update mastery → 3. save → 4. update SR scheduler.
    """
    try:
        existing = get_concept(subject, concept) or dict(_DEFAULT_CONCEPT)
        updated = update_mastery(existing, score)
        update_concept(subject, concept, updated)
        update_after_review(subject, concept, score)
        if score < 0.5:
            add_to_queue(subject, concept)
        return updated
    except Exception as e:
        log.warning("record_attempt failed for %s/%s: %s", subject, concept, e)
        return dict(_DEFAULT_CONCEPT)


def mark_avoided(subject: str, concept: str) -> None:
    """User skipped or said 'I don't know' without attempting."""
    try:
        existing = get_concept(subject, concept) or dict(_DEFAULT_CONCEPT)
        existing["avoided"] = True
        existing["attempts"] = existing.get("attempts", 0) + 1
        existing["last_seen"] = datetime.now().isoformat()
        update_concept(subject, concept, existing)
        add_to_queue(subject, concept)
    except Exception as e:
        log.warning("mark_avoided failed: %s", e)


def mark_concept_introduced(subject: str, concept: str) -> None:
    """First time a concept appears in a session."""
    try:
        existing = get_concept(subject, concept)
        if existing is None:
            update_concept(subject, concept, {
                **_DEFAULT_CONCEPT,
                "status": "familiar",
                "last_seen": datetime.now().isoformat()
            })
        add_to_queue(subject, concept)
    except Exception as e:
        log.warning("mark_concept_introduced failed: %s", e)


# ---------------------------------------------------------------------------
# Read helpers
# ---------------------------------------------------------------------------

def get_weak_concepts(subject: str, limit: int = 5) -> list:
    """Return up to `limit` concept names where weak=True, sorted by mastery_score asc."""
    try:
        data = load_subject(subject)
        weak = [
            (name, c.get("mastery_score", 0.0))
            for name, c in data.get("concepts", {}).items()
            if c.get("weak")
        ]
        weak.sort(key=lambda x: x[1])
        return [name for name, _ in weak[:limit]]
    except Exception:
        return []


def get_avoided_concepts(subject: str) -> list:
    """Return all concept names where avoided=True."""
    try:
        data = load_subject(subject)
        return [
            name for name, c in data.get("concepts", {}).items()
            if c.get("avoided")
        ]
    except Exception:
        return []


def get_session_progress(subject: str, session_events: list) -> dict:
    """Calculate session-level stats from raw event list."""
    try:
        data = load_subject(subject)
        concepts_before = {
            name: c.get("mastery_score", 0.0)
            for name, c in data.get("concepts", {}).items()
        }

        introduced = set()
        scores = []
        mastered_this = []
        improved = []

        for event in session_events:
            concept = event.get("concept", "")
            score = event.get("score")
            etype = event.get("type", "")

            if etype == "question" and concept:
                introduced.add(concept)
            if score is not None and etype == "answer":
                scores.append((concept, score))

        # Re-load after session to compare
        data_after = load_subject(subject)
        for name, new_c in data_after.get("concepts", {}).items():
            old_score = concepts_before.get(name, 0.0)
            new_score = new_c.get("mastery_score", 0.0)
            if new_score > old_score:
                improved.append(name)
            if new_c.get("status") == "mastered" and old_score < 0.81:
                mastered_this.append(name)

        all_scores = [s for _, s in scores]
        avg = round(sum(all_scores) / len(all_scores), 3) if all_scores else 0.0

        sorted_scores = sorted(scores, key=lambda x: x[1])
        weakest = sorted_scores[0][0] if sorted_scores else None
        strongest = sorted_scores[-1][0] if sorted_scores else None

        return {
            "concepts_introduced": len(introduced),
            "concepts_improved": len(improved),
            "concepts_mastered": len(mastered_this),
            "average_score": avg,
            "weakest_concept": weakest,
            "strongest_concept": strongest,
        }
    except Exception as e:
        log.warning("get_session_progress failed: %s", e)
        return {
            "concepts_introduced": 0,
            "concepts_improved": 0,
            "concepts_mastered": 0,
            "average_score": 0.0,
            "weakest_concept": None,
            "strongest_concept": None,
        }


def should_move_on(subject: str, current_concept: str) -> bool:
    """Return True if user is ready to move past current_concept."""
    try:
        c = get_concept(subject, current_concept)
        if not c:
            return False
        return c.get("mastery_score", 0.0) >= 0.7 and c.get("correct", 0) >= 2
    except Exception:
        return False


def get_overall_progress(subject: str) -> dict:
    """Return combined mastery + SR stats for a subject."""
    try:
        from learning.scheduler import queue_stats
        data = load_subject(subject)
        summary = get_mastery_summary(data)
        sr = queue_stats(subject)
        return {
            "subject": subject,
            **summary,
            "sr_due_today": sr["due_today"],
            "sr_overdue": sr["overdue"],
        }
    except Exception as e:
        log.warning("get_overall_progress failed: %s", e)
        return {"subject": subject}
