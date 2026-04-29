#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
mastery_model.py — Mastery scoring engine.
Defines what mastery means, calculates scores, tracks forgetting curve.
Pure functions — no file I/O.
"""

from datetime import datetime

# ---------------------------------------------------------------------------
# Mastery levels
# ---------------------------------------------------------------------------

LEVELS = ["unknown", "familiar", "understood", "mastered"]
LEVEL_THRESHOLDS = {
    "unknown":    (0.0,  0.25),
    "familiar":   (0.26, 0.50),
    "understood": (0.51, 0.80),
    "mastered":   (0.81, 1.00),
}

# Scoring weights
WEIGHTS = {
    "correctness":   0.40,
    "explanation":   0.35,
    "speed":         0.10,
    "confidence":    0.15,
}


# ---------------------------------------------------------------------------
# Core scoring
# ---------------------------------------------------------------------------

def calculate_score(correctness: float | None = None,
                    explanation: float | None = None,
                    speed: float | None = None,
                    confidence: float | None = None) -> float:
    """
    Compute weighted composite mastery score from available inputs.
    Missing components (None) have their weight redistributed equally
    among provided components.
    Returns float 0.0–1.0, rounded to 3 decimal places.
    """
    inputs = {
        "correctness": correctness,
        "explanation": explanation,
        "speed": speed,
        "confidence": confidence,
    }
    provided = {k: v for k, v in inputs.items() if v is not None}
    if not provided:
        return 0.0

    # Redistribute weight of missing components
    missing_weight = sum(WEIGHTS[k] for k in inputs if k not in provided)
    bonus_per_provided = missing_weight / len(provided)

    score = 0.0
    for k, v in provided.items():
        score += (WEIGHTS[k] + bonus_per_provided) * max(0.0, min(1.0, v))

    return round(min(1.0, max(0.0, score)), 3)


def score_to_level(score: float) -> str:
    """Return mastery level string from score float."""
    for level, (low, high) in LEVEL_THRESHOLDS.items():
        if low <= score <= high:
            return level
    return "mastered" if score > 1.0 else "unknown"


def level_to_int(level: str) -> int:
    """Return 0–3 integer for a level string."""
    try:
        return LEVELS.index(level)
    except ValueError:
        return 0


# ---------------------------------------------------------------------------
# Forgetting curve
# ---------------------------------------------------------------------------

def apply_decay(score: float, last_seen_iso: str) -> float:
    """
    Apply forgetting curve decay.
    Formula: score * (0.9 ** days_since_seen)
    Returns decayed score, minimum 0.0.
    """
    try:
        last_seen = datetime.fromisoformat(last_seen_iso)
        days = max(0, (datetime.now() - last_seen).days)
        decayed = score * (0.9 ** days)
        return round(max(0.0, decayed), 3)
    except Exception:
        return score


# ---------------------------------------------------------------------------
# Concept update
# ---------------------------------------------------------------------------

def update_mastery(concept_data: dict, new_score: float) -> dict:
    """
    Update concept dict with new evidence using exponential moving average.
    EMA formula: new_mastery = 0.4 * new_score + 0.6 * old_mastery
    Does NOT write to disk — returns updated dict.
    """
    alpha = 0.4
    old_score = concept_data.get("mastery_score", 0.0)
    new_mastery = round(alpha * new_score + (1 - alpha) * old_score, 3)
    new_mastery = min(1.0, max(0.0, new_mastery))

    concept_data["mastery_score"] = new_mastery
    concept_data["status"] = score_to_level(new_mastery)
    concept_data["attempts"] = concept_data.get("attempts", 0) + 1
    concept_data["last_score"] = round(new_score, 3)
    concept_data["last_seen"] = datetime.now().isoformat()

    if new_score >= 0.7:
        concept_data["correct"] = concept_data.get("correct", 0) + 1

    # Mark weak if struggling after at least 2 attempts
    if new_mastery < 0.5 and concept_data["attempts"] >= 2:
        concept_data["weak"] = True
    elif new_mastery >= 0.65:
        concept_data["weak"] = False

    return concept_data


# ---------------------------------------------------------------------------
# Mastery checks
# ---------------------------------------------------------------------------

def is_mastered(concept_data: dict) -> bool:
    """Return True if concept is fully mastered."""
    return (concept_data.get("status") == "mastered" and
            concept_data.get("mastery_score", 0.0) >= 0.81)


def needs_review(concept_data: dict) -> bool:
    """Return True if decayed score drops below 0.6 — time to review."""
    score = concept_data.get("mastery_score", 0.0)
    last_seen = concept_data.get("last_seen")
    if last_seen:
        score = apply_decay(score, last_seen)
    return score < 0.6


# ---------------------------------------------------------------------------
# Subject summary
# ---------------------------------------------------------------------------

def get_mastery_summary(subject_data: dict) -> dict:
    """
    Return a summary of mastery levels across all concepts in a subject.
    """
    concepts = subject_data.get("concepts", {})
    by_level = {"unknown": 0, "familiar": 0, "understood": 0, "mastered": 0}
    weak = []
    avoided = []

    for name, data in concepts.items():
        level = data.get("status", "unknown")
        by_level[level] = by_level.get(level, 0) + 1
        if data.get("weak"):
            weak.append(name)
        if data.get("avoided"):
            avoided.append(name)

    total = len(concepts)
    advanced = by_level["understood"] + by_level["mastered"]
    ready = (advanced / total >= 0.70) if total > 0 else False

    return {
        "total_concepts": total,
        "by_level": by_level,
        "weak_concepts": weak,
        "avoided_concepts": avoided,
        "ready_for_next": ready,
    }
