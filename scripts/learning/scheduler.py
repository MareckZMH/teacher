#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
scheduler.py — Spaced repetition scheduler using SM-2 algorithm.
Decides what to review today, when to schedule next reviews.
"""

from datetime import date, timedelta

from memory.memory import (load_subject, load_sr_queue, save_sr_queue)

MIN_EASE = 1.3


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _find_item(queue: list, subject: str, concept: str) -> int | None:
    """Return index of queue item or None."""
    for i, item in enumerate(queue):
        if item["subject"] == subject and item["concept"] == concept:
            return i
    return None


def _today() -> str:
    return date.today().isoformat()


def _add_days(from_date: str, days: int) -> str:
    d = date.fromisoformat(from_date)
    return (d + timedelta(days=days)).isoformat()


# ---------------------------------------------------------------------------
# Queue management
# ---------------------------------------------------------------------------

def add_to_queue(subject: str, concept: str) -> None:
    """Add concept to SR queue with default SM-2 values. No-op if already present."""
    data = load_sr_queue()
    if _find_item(data["queue"], subject, concept) is not None:
        return
    data["queue"].append({
        "subject": subject,
        "concept": concept,
        "due_date": _today(),
        "interval_days": 1,
        "ease_factor": 2.5,
        "repetitions": 0
    })
    save_sr_queue(data)


def remove_from_queue(subject: str, concept: str) -> None:
    """Remove concept from queue. No-op if not found."""
    data = load_sr_queue()
    idx = _find_item(data["queue"], subject, concept)
    if idx is not None:
        data["queue"].pop(idx)
        save_sr_queue(data)


# ---------------------------------------------------------------------------
# Due items
# ---------------------------------------------------------------------------

def get_due_today(subject: str | None = None) -> list:
    """Return queue items where due_date <= today, sorted most overdue first."""
    today = _today()
    data = load_sr_queue()
    due = [
        item for item in data["queue"]
        if item["due_date"] <= today
        and (subject is None or item["subject"] == subject)
    ]
    due.sort(key=lambda x: x["due_date"])
    return due


def get_overdue(subject: str | None = None) -> list:
    """Return items strictly overdue (due_date < today)."""
    today = _today()
    data = load_sr_queue()
    return [
        item for item in data["queue"]
        if item["due_date"] < today
        and (subject is None or item["subject"] == subject)
    ]


# ---------------------------------------------------------------------------
# SM-2 update
# ---------------------------------------------------------------------------

def update_after_review(subject: str, concept: str, score: float) -> None:
    """
    Apply SM-2 algorithm after a review.
    If mastered (score >= 0.81) for 3+ consecutive reps, remove from queue.
    """
    data = load_sr_queue()
    idx = _find_item(data["queue"], subject, concept)
    if idx is None:
        return

    item = data["queue"][idx]
    reps = item["repetitions"]
    ef = item["ease_factor"]
    interval = item["interval_days"]

    if score < 0.6:
        # Failed — reset
        new_reps = 0
        new_interval = 1
        new_ef = ef  # ease_factor unchanged on failure
    else:
        new_reps = reps + 1
        # SM-2 interval progression
        if new_reps == 1:
            new_interval = 1
        elif new_reps == 2:
            new_interval = 6
        else:
            new_interval = round(interval * ef)
        # Update ease factor
        new_ef = ef + (0.1 - (1 - score) * (0.08 + (1 - score) * 0.02))
        new_ef = max(MIN_EASE, round(new_ef, 3))

    item["repetitions"] = new_reps
    item["interval_days"] = new_interval
    item["ease_factor"] = new_ef
    item["due_date"] = _add_days(_today(), new_interval)
    data["queue"][idx] = item

    # Mastered — remove from queue
    if score >= 0.81 and new_reps >= 3:
        data["queue"].pop(idx)

    save_sr_queue(data)


# ---------------------------------------------------------------------------
# Warmup selection
# ---------------------------------------------------------------------------

def get_warmup_set(subject: str, count: int = 3) -> list:
    """
    Return up to `count` concept names due for review.
    Priority: overdue > due today > weakest concepts not yet queued.
    Returns concept name strings only.
    """
    overdue = [i["concept"] for i in get_overdue(subject)]
    due = [i["concept"] for i in get_due_today(subject)
           if i["concept"] not in overdue]

    selected = (overdue + due)[:count]

    # Fill remainder from weakest unqueued concepts
    if len(selected) < count:
        try:
            subj_data = load_subject(subject)
            concepts = subj_data.get("concepts", {})
            queued = set(selected)
            extras = sorted(
                [(name, c.get("mastery_score", 0.0))
                 for name, c in concepts.items()
                 if name not in queued],
                key=lambda x: x[1]
            )
            for name, _ in extras:
                if len(selected) >= count:
                    break
                selected.append(name)
        except Exception:
            pass

    return selected[:count]


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def queue_stats(subject: str | None = None) -> dict:
    """Return summary stats for the SR queue."""
    data = load_sr_queue()
    items = data["queue"]
    if subject:
        items = [i for i in items if i["subject"] == subject]

    today = _today()
    due = [i for i in items if i["due_date"] <= today]
    overdue = [i for i in items if i["due_date"] < today]
    future = [i for i in items if i["due_date"] > today]
    next_due = min((i["due_date"] for i in future), default=None)

    return {
        "total_queued": len(items),
        "due_today": len(due),
        "overdue": len(overdue),
        "next_due": next_due,
    }
