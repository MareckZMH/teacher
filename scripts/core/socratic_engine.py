#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
socratic_engine.py — Behavioral core of the teacher skill.
State machine for the Socratic teaching loop.
Detects shortcuts, enforces hard pushback, manages approach switching.
Never generates content — tells Gemini CLI what to do and say.
"""

import logging
from datetime import datetime

from memory.session_manager import log_event
from learning.progress_tracker import (record_attempt, mark_avoided,
                                        should_move_on)
from learning.mastery_model import score_to_level

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shortcut detection patterns
# ---------------------------------------------------------------------------

DIRECT_REQUEST_PHRASES = [
    "just tell me", "give me the answer", "what's the answer",
    "tell me how", "just show me", "skip this", "i don't want to",
    "can you just", "please just", "just give", "what is the answer",
]

FAKE_ATTEMPT_SIGNALS = [
    "idk", "dunno", "no idea", "i don't know", "not sure",
    "maybe", "probably", "i have no idea", "no clue",
]

FRUSTRATION_SIGNALS = [
    "this is hard", "i give up", "i can't", "i don't understand",
    "this makes no sense", "forget it", "this is too hard",
    "i'm lost", "i'm confused", "i'm stuck",
]

APPROACHES = ["socratic", "analogy", "example-first", "breakdown", "feynman_5yo", "trap_question"]


# ---------------------------------------------------------------------------
# State factory
# ---------------------------------------------------------------------------

def new_interaction(subject: str, concept: str) -> dict:
    """Return a fresh interaction state dict for a concept."""
    return {
        "subject": subject,
        "concept": concept,
        "phase": "questioning",
        "attempt_count": 0,
        "consecutive_failures": 0,
        "consecutive_successes": 0,
        "difficulty_modifier": 0, # -1 to +1
        "last_question_scaffold": None,
        "approach_used": "socratic",
        "shortcut_attempts": 0,
        "frustration_signals": 0,
        "ready_to_advance": False,
        "started_at": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# Shortcut detection
# ---------------------------------------------------------------------------

def detect_shortcut(user_input: str) -> str | None:
    """
    Detect if user is trying to shortcut.
    Returns: "direct_request" | "fake_attempt" | "frustration" | None
    """
    text = user_input.lower().strip()
    words = text.split()

    # Direct request
    if any(phrase in text for phrase in DIRECT_REQUEST_PHRASES):
        return "direct_request"

    # Frustration
    if any(phrase in text for phrase in FRUSTRATION_SIGNALS):
        return "frustration"

    # Fake attempt: short + contains uncertainty markers
    if len(words) <= 5 and any(signal in text for signal in FAKE_ATTEMPT_SIGNALS):
        return "fake_attempt"

    # Extremely short with question mark and no substance
    if len(words) <= 3 and "?" in text:
        return "fake_attempt"

    return None


# ---------------------------------------------------------------------------
# Pushback responses
# ---------------------------------------------------------------------------

def get_pushback_response(shortcut_type: str, attempt_count: int,
                          concept: str) -> str:
    """
    Return the exact pushback message for Gemini CLI to deliver verbatim.
    Hard mode — no surrender.
    """
    if shortcut_type == "direct_request":
        if attempt_count <= 1:
            return (
                f"You're asking me to give you the answer. I won't.\n"
                f"What do you already know about {concept}? Start there. "
                f"Even one sentence is enough to begin."
            )
        else:
            return (
                f"Still not going to give it to you.\n"
                f"Break it down smaller. What is ONE thing you know "
                f"that is related to {concept}? Anything at all."
            )

    if shortcut_type == "fake_attempt":
        return (
            "That's not an attempt — that's a pass.\n"
            "Try something. Even if it's completely wrong, say it out loud. "
            "Wrong answers teach more than silence."
        )

    if shortcut_type == "frustration":
        return (
            f"I hear you — this is hard. That's the point.\n"
            f"Let's approach it differently. Forget the big picture for a second.\n"
            f"What is the smallest piece of {concept} that you DO understand? "
            f"Start there. One tiny thing."
        )

    return f"I need you to attempt this. What do you know about {concept}?"


# ---------------------------------------------------------------------------
# Answer evaluation
# ---------------------------------------------------------------------------

def evaluate_attempt(user_answer: str, expected_keywords: list,
                     concept: str) -> dict:
    """
    Score the user's answer without AI.
    Returns evaluation dict with score, keywords, verdict, and next_action.
    """
    text = user_answer.lower()
    words = user_answer.split()

    # Keyword scoring
    found = [kw for kw in expected_keywords if kw.lower() in text]
    missing = [kw for kw in expected_keywords if kw.lower() not in text]
    coverage = len(found) / len(expected_keywords) if expected_keywords else 0.5

    # Length bonus
    length_bonus = 0.1 if len(words) > 15 else 0.0

    score = round(min(1.0, coverage + length_bonus), 3)

    # Verdict
    if score >= 0.7:
        verdict = "correct"
    elif score >= 0.4:
        verdict = "partial"
    else:
        verdict = "wrong"

    return {
        "score": score,
        "keywords_found": found,
        "keywords_missing": missing,
        "verdict": verdict,
        "next_action": "advance",   # placeholder — set by caller using state
    }


# ---------------------------------------------------------------------------
# State transitions
# ---------------------------------------------------------------------------

def advance_interaction(state: dict, score: float,
                        session: dict, subject: str) -> dict:
    """Called when user answers correctly. Updates state and logs."""
    state["attempt_count"] += 1
    state["consecutive_failures"] = 0
    state["consecutive_successes"] = state.get("consecutive_successes", 0) + 1
    
    # Adaptive difficulty
    if state["consecutive_successes"] >= 2:
        state["difficulty_modifier"] = min(1, state.get("difficulty_modifier", 0) + 1)
        state["consecutive_successes"] = 0

    state["ready_to_advance"] = should_move_on(subject, state["concept"])
    state["phase"] = "moving_on" if state["ready_to_advance"] else "questioning"

    try:
        record_attempt(subject, state["concept"], score)
        log_event(session, "answer", state["concept"],
                  f"score={score}", score=score)
    except Exception as e:
        log.warning("advance_interaction log failed: %s", e)

    return state


def register_failure(state: dict, score: float,
                     session: dict, subject: str) -> dict:
    """Called when user answers incorrectly."""
    state["attempt_count"] += 1
    state["consecutive_failures"] = state.get("consecutive_failures", 0) + 1

    try:
        record_attempt(subject, state["concept"], score)
        log_event(session, "answer", state["concept"],
                  f"score={score}", score=score)
    except Exception as e:
        log.warning("register_failure log failed: %s", e)

    return state


def register_shortcut(state: dict, shortcut_type: str,
                      session: dict) -> dict:
    """Called when a shortcut is detected."""
    state["shortcut_attempts"] = state.get("shortcut_attempts", 0) + 1
    if shortcut_type == "frustration":
        state["frustration_signals"] = state.get("frustration_signals", 0) + 1

    try:
        log_event(session, "shortcut_attempt", state["concept"], shortcut_type)
    except Exception as e:
        log.warning("register_shortcut log failed: %s", e)

    return state


def change_approach(state: dict) -> dict:
    """
    Called after 3 consecutive failures.
    Cycles through teaching approaches. Resets consecutive_failures.
    """
    current = state.get("approach_used", "socratic")
    idx = APPROACHES.index(current) if current in APPROACHES else 0
    next_approach = APPROACHES[(idx + 1) % len(APPROACHES)]
    state["approach_used"] = next_approach
    state["consecutive_failures"] = 0
    return state


# ---------------------------------------------------------------------------
# Approach instructions for Gemini CLI
# ---------------------------------------------------------------------------

def get_approach_instruction(approach: str, concept: str) -> str:
    """
    Return a directive for Gemini CLI telling it HOW to teach next.
    These strings are delivered as internal instructions to the model.
    """
    instructions = {
        "analogy": (
            f"Switch to analogy mode for {concept}.\n"
            "Find something from the user's known context (their projects, daily life, "
            "things they've mentioned) and draw a clear parallel.\n"
            f"Do NOT explain {concept} directly yet — explain the analogy first.\n"
            f"Then ask: 'Does that analogy help clarify what {concept} is doing?'"
        ),
        "example-first": (
            f"Switch to example-first mode for {concept}.\n"
            f"Give one concrete real-world example of {concept} in action BEFORE "
            "asking any question.\n"
            "Keep it short — one scenario, clearly described.\n"
            "Then ask: 'What pattern do you notice in that example?'"
        ),
        "breakdown": (
            f"Switch to breakdown mode for {concept}.\n"
            f"Decompose {concept} into its 3 smallest possible sub-parts.\n"
            "Ask ONLY about the first sub-part. Ignore the rest for now.\n"
            "Once the user understands the first part, move to the second."
        ),
        "socratic": (
            f"Return to Socratic mode for {concept}.\n"
            "Ask a leading question that makes the user discover the answer themselves.\n"
            "Do not give hints unless they have failed twice on this specific question."
        ),
        "feynman_5yo": (
            f"You are a very curious 5-year-old who knows NOTHING about {concept}.\n"
            f"Ask the user to explain it to you. Every time they give an answer, "
            "ask 'But why?' or 'What does [jargon word] mean?' at least twice.\n"
            "Force them to use simple analogies and zero technical language."
        ),
        "trap_question": (
            f"Ask a 'trap' question about {concept}.\n"
            "Present a common misconception as a fact and ask the user if they agree.\n"
            "Example: 'Since a house costs me money every month, that means it's an asset for the bank, right?'\n"
            "Wait for them to correct you. If they agree, they haven't mastered it."
        ),
    }
    return instructions.get(approach, instructions["socratic"])


# ---------------------------------------------------------------------------
# Block detection
# ---------------------------------------------------------------------------

def is_blocked(state: dict) -> bool:
    """
    Return True if user has attempted to shortcut 3+ times on this concept.
    Blocked = move on forcibly.
    """
    return state.get("shortcut_attempts", 0) >= 3


def get_blocked_message(concept: str) -> str:
    """Final firm message when a concept is blocked."""
    return (
        f"We're going in circles on {concept}.\n"
        "I'm marking this concept for intensive review. We'll come back to it.\n"
        "Moving on."
    )
