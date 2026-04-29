#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
content_engine.py — Content brief generator.
Tells Gemini CLI WHAT to generate, HOW, and with what constraints.
Never generates content itself — produces structured briefs.
"""

import logging

from memory.memory import load_subject, load_profile
from learning.mastery_model import score_to_level, get_mastery_summary
from learning.progress_tracker import get_weak_concepts

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constraint banks
# ---------------------------------------------------------------------------

MERMAID_HINT = (
    "If the concept involves a process, flow, or relationship, "
    "include a Mermaid.js diagram (using ```mermaid ... ```) to visualize it."
)

CONSTRAINTS_BY_LEVEL = {
    "unknown": [
        "use plain language throughout",
        "no jargon without an immediate definition",
        "start with WHY this concept matters, not WHAT it is",
        "keep explanation to 3 sentences maximum before giving an example",
        MERMAID_HINT,
    ],
    "familiar": [
        "use plain language but introduce correct terminology",
        "connect to something the user likely already knows",
        "give at least one concrete example",
        MERMAID_HINT,
    ],
    "understood": [
        "use precise technical terminology",
        "connect to adjacent concepts",
        "discuss at least one tradeoff or limitation",
        MERMAID_HINT,
    ],
    "mastered": [
        "challenge assumptions — do not explain basics",
        "discuss edge cases and production-level tradeoffs",
        "ask the user to evaluate your explanation critically",
        MERMAID_HINT,
    ],
}

CODING_CONSTRAINTS = [
    "use runnable code if possible",
    "add inline comments explaining each step",
    "show expected output after the code",
]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_concept_level(subject: str, concept: str) -> str:
    try:
        data = load_subject(subject)
        c = data.get("concepts", {}).get(concept, {})
        return c.get("status", "unknown")
    except Exception:
        return "unknown"


def _get_language(profile: dict) -> str:
    lang = profile.get("preferred_language", "en")
    return lang if lang in ("en", "fr") else "en"


def _get_context_hints(profile: dict, subject: str) -> list:
    hints = []
    style = profile.get("learning_style", "")
    if style:
        hints.append(f"user prefers {style} learning style")
    name = profile.get("name", "")
    if name:
        hints.append(f"user's name is {name}")
    # Project context (if stored in profile)
    projects = profile.get("projects", [])
    for p in projects[:2]:
        hints.append(f"user is building: {p}")
    return hints


def _is_coding_subject(subject: str) -> bool:
    coding_keywords = [
        "python", "javascript", "react", "node", "sql", "api", "code",
        "programming", "typescript", "rust", "java", "go", "backend",
        "frontend", "database", "algorithm", "data structure",
    ]
    return any(kw in subject.lower() for kw in coding_keywords)


# ---------------------------------------------------------------------------
# Brief builders
# ---------------------------------------------------------------------------

def build_explanation_brief(subject: str, concept: str) -> dict:
    """Brief for explaining a concept at the right level."""
    profile = load_profile()
    level = _get_concept_level(subject, concept)
    constraints = list(CONSTRAINTS_BY_LEVEL.get(level, CONSTRAINTS_BY_LEVEL["unknown"]))
    if _is_coding_subject(subject):
        constraints.append("include a minimal code example if relevant")

    return {
        "type": "explanation",
        "concept": concept,
        "subject": subject,
        "target_level": _next_level(level),
        "user_current_level": level,
        "constraints": constraints,
        "context_hints": _get_context_hints(profile, subject),
        "length": "short" if level in ("unknown", "familiar") else "medium",
        "language": _get_language(profile),
        "avoid": ["lengthy preamble", "summarizing what was just said"],
    }


def build_analogy_brief(subject: str, concept: str,
                        user_background: str | None = None) -> dict:
    """Brief requesting an analogy for a concept."""
    profile = load_profile()
    hints = _get_context_hints(profile, subject)
    if user_background:
        hints.append(f"user background: {user_background}")

    return {
        "type": "analogy",
        "concept": concept,
        "subject": subject,
        "target_level": "understood",
        "user_current_level": _get_concept_level(subject, concept),
        "constraints": [
            "analogy must come before any direct explanation",
            "use something from the user's known background if possible",
            "make the mapping explicit: X is like Y because Z",
            "keep analogy to 2–3 sentences max",
        ],
        "context_hints": hints,
        "length": "short",
        "language": _get_language(profile),
        "avoid": ["overextending the analogy", "mixing multiple analogies"],
    }


def build_example_brief(subject: str, concept: str,
                        difficulty: int = 2) -> dict:
    """Brief for a code or real-world example."""
    profile = load_profile()
    level = _get_concept_level(subject, concept)
    constraints = []

    if difficulty <= 2:
        constraints = [
            "one concept at a time — keep it minimal",
            "beginner-friendly variable names",
        ]
    elif difficulty <= 4:
        constraints = [
            "realistic scenario — not a toy example",
            "multiple concepts interacting naturally",
        ]
    else:
        constraints = [
            "production-level — show real tradeoffs",
            "include at least one thing that could go wrong",
        ]

    if _is_coding_subject(subject):
        constraints.extend(CODING_CONSTRAINTS)

    return {
        "type": "example",
        "concept": concept,
        "subject": subject,
        "target_level": level,
        "user_current_level": level,
        "constraints": constraints,
        "context_hints": _get_context_hints(profile, subject),
        "length": "short" if difficulty <= 2 else "medium",
        "language": _get_language(profile),
        "avoid": ["abstract examples with no real-world grounding"],
    }


def build_wrong_example_brief(subject: str, concept: str) -> dict:
    """Brief for a deliberately wrong/buggy example (trap)."""
    profile = load_profile()
    return {
        "type": "wrong_example",
        "concept": concept,
        "subject": subject,
        "target_level": "understood",
        "user_current_level": _get_concept_level(subject, concept),
        "constraints": [
            "introduce exactly ONE subtle mistake",
            "the mistake must relate to a common misconception about this concept",
            "do not point out the mistake — let the user find it",
            "end with: 'What is wrong here?'",
            "make the rest of the example look correct and professional",
        ],
        "context_hints": _get_context_hints(profile, subject),
        "length": "short",
        "language": _get_language(profile),
        "avoid": ["obvious mistakes", "multiple errors", "explaining the answer"],
    }


def build_mini_lesson_brief(subject: str, concept: str) -> dict:
    """Brief for a focused 3–5 minute lesson."""
    profile = load_profile()
    level = _get_concept_level(subject, concept)
    return {
        "type": "mini_lesson",
        "concept": concept,
        "subject": subject,
        "target_level": _next_level(level),
        "user_current_level": level,
        "constraints": [
            "start with one question to prime thinking — before any explanation",
            "explain in 2–3 short paragraphs maximum",
            "include one example",
            "end with one question to check understanding",
            "do NOT summarize at the end — end on a question, not a conclusion",
        ],
        "context_hints": _get_context_hints(profile, subject),
        "length": "medium",
        "language": _get_language(profile),
        "avoid": ["long introductions", "summarizing at the end",
                  "multiple questions at once"],
    }


def get_session_brief(subject: str) -> dict:
    """Build an overall brief for starting a new session."""
    from learning.curriculum_builder import get_current_unit
    from learning.scheduler import queue_stats
    from interaction.warmup import warmup_required

    profile = load_profile()
    try:
        data = load_subject(subject)
        summary = get_mastery_summary(data)
    except Exception:
        summary = {}

    try:
        unit = get_current_unit(subject)
    except Exception:
        unit = None

    try:
        sr = queue_stats(subject)
        due_today = sr.get("due_today", 0)
    except Exception:
        due_today = 0

    concepts_today = unit.get("concepts", [])[:4] if unit else []
    duration = max(15, len(concepts_today) * 8 + (10 if due_today > 0 else 0))

    return {
        "subject": subject,
        "current_unit": unit,
        "concepts_to_cover": concepts_today,
        "warm_up_required": warmup_required(subject),
        "suggested_duration_minutes": duration,
        "language": _get_language(profile),
        "user_level_summary": summary,
        "sr_due_today": due_today,
        "weak_concepts": get_weak_concepts(subject),
    }


def build_challenge_brief(subject: str, concept: str) -> dict:
    """Brief for an advanced challenge problem."""
    profile = load_profile()
    return {
        "type": "challenge",
        "concept": concept,
        "subject": subject,
        "target_level": "mastered",
        "user_current_level": _get_concept_level(subject, concept),
        "constraints": [
            "do not provide hints unless the user explicitly asks",
            "problem must require combining at least 2 concepts",
            "use a real-world scenario — not abstract",
            "there should be multiple valid approaches",
        ],
        "context_hints": _get_context_hints(profile, subject),
        "length": "medium",
        "language": _get_language(profile),
        "avoid": ["giving away the approach in the problem statement",
                  "single-concept problems"],
    }


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _next_level(current: str) -> str:
    levels = ["unknown", "familiar", "understood", "mastered"]
    try:
        idx = levels.index(current)
        return levels[min(idx + 1, len(levels) - 1)]
    except ValueError:
        return "familiar"
