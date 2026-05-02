#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
feynman.py — Manages the Feynman check.
Ask the user to explain a concept from scratch. Their explanation reveals gaps.
Gaps become the next questions.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from memory.memory import get_teacher_dir
from interaction.quiz_engine import get_feynman_scaffold
from learning.mastery_model import calculate_score
from learning.progress_tracker import record_attempt

log = logging.getLogger(__name__)

SESSIONS_DIR = get_teacher_dir() / "sessions"

# Words that signal an example is being given
EXAMPLE_SIGNALS = [
    "example", "for instance", "like when", "imagine", "suppose",
    "e.g", "such as", "consider", "take", "let's say", "for example",
]

# High-frequency jargon markers (long technical words without explanation)
JARGON_THRESHOLD = 0.40  # If >40% of words are >8 chars, likely jargon-heavy


# ---------------------------------------------------------------------------
# Feynman session
# ---------------------------------------------------------------------------

def start_feynman(concept: str, subject: str) -> dict:
    """
    Initialize a Feynman session dict.
    Caller (Gemini CLI) delivers the prompt to the user.
    """
    scaffold = get_feynman_scaffold(concept)
    return {
        "concept": concept,
        "subject": subject,
        "prompt_given": scaffold["prompt_template"],
        "scoring_hints": scaffold["scoring_hints"],
        "user_explanation": "",
        "gaps_found": [],
        "strengths_found": [],
        "score": 0.0,
        "verdict": "weak",
        "follow_up_questions": [],
        "started_at": datetime.now().isoformat(),
    }


def evaluate_explanation(feynman_session: dict, user_explanation: str,
                         concept_keywords: list | None = None) -> dict:
    """
    Score the user's explanation using text heuristics (no AI call).
    Returns updated feynman_session dict with score, gaps, strengths, verdict.
    """
    keywords = concept_keywords or []
    text_lower = user_explanation.lower()
    words = user_explanation.split()
    word_count = len(words)

    # --- Length score ---
    if word_count < 20:
        length_score = 0.1
    elif word_count < 50:
        length_score = 0.5
    else:
        length_score = 1.0

    # --- Keyword coverage ---
    found = [kw for kw in keywords if kw.lower() in text_lower]
    missing = [kw for kw in keywords if kw.lower() not in text_lower]
    keyword_coverage = len(found) / len(keywords) if keywords else 0.5

    # --- Example present ---
    example_present = 1.0 if any(sig in text_lower for sig in EXAMPLE_SIGNALS) else 0.0

    # --- Jargon ratio ---
    long_words = [w for w in words if len(w) > 8]
    jargon_ratio = len(long_words) / word_count if word_count > 0 else 0.0
    jargon_penalty = 0.6 if jargon_ratio > JARGON_THRESHOLD else 1.0

    # --- Composite score ---
    raw_explanation = length_score * max(example_present, 0.3) * jargon_penalty
    score = calculate_score(
        correctness=keyword_coverage,
        explanation=raw_explanation,
        speed=None,
        confidence=None,
    )

    # --- Verdict ---
    if score >= 0.7:
        verdict = "strong"
    elif score >= 0.4:
        verdict = "partial"
    else:
        verdict = "weak"

    # --- Follow-up questions from gaps ---
    concept = feynman_session["concept"]
    follow_ups = [
        f"You didn't mention {gap}. Can you explain how {gap} relates to {concept}?"
        for gap in missing[:3]
    ]
    if example_present == 0.0:
        follow_ups.append(
            f"Can you give a concrete example of {concept} in action?"
        )

    feynman_session.update({
        "user_explanation": user_explanation,
        "gaps_found": missing,
        "strengths_found": found,
        "score": score,
        "verdict": verdict,
        "follow_up_questions": follow_ups,
    })
    return feynman_session


def save_feynman_result(feynman_session: dict, subject: str) -> None:
    """Persist result — update mastery and save session file."""
    concept = feynman_session["concept"]
    score = feynman_session["score"]

    # Update mastery via progress tracker
    record_attempt(subject, concept, score, event_type="feynman")

    # Save feynman session file
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    slug = concept.lower().replace(" ", "_")[:30]
    path = SESSIONS_DIR / f"feynman_{slug}_{date_str}.json"

    try:
        path.write_text(
            json.dumps(feynman_session, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    except Exception as e:
        log.warning("Could not save feynman result: %s", e)


def get_gap_questions(feynman_session: dict) -> list:
    """Return follow-up questions targeting gaps found in the explanation."""
    return feynman_session.get("follow_up_questions", [])
