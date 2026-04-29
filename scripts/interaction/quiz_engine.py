#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
quiz_engine.py — Question scaffold generator.
Produces question STRUCTURES that Gemini CLI uses to generate real questions.
Pure data/logic — no file I/O, no AI calls.
"""

# ---------------------------------------------------------------------------
# Template library
# ---------------------------------------------------------------------------

# Each entry: (template, follow_up_template, hint_template, expected_keywords_hint)
TEMPLATES = {
    "recall": [
        {
            "template": "Can you explain what {concept} is in your own words?",
            "follow_up": "Good. Now give me a real-world example of {concept} in action.",
            "hint": "Think about what problem {concept} was designed to solve.",
        },
        {
            "template": "Without looking anything up — what do you know about {concept}?",
            "follow_up": "Interesting. How does {concept} differ from what came before it?",
            "hint": "Start with: '{concept} is used when...'",
        },
    ],
    "application": [
        {
            "template": "How would you use {concept} to solve a real problem in your current project?",
            "follow_up": "What could go wrong with that approach? What's the failure mode?",
            "hint": "Think of a concrete scenario — not a theoretical one.",
        },
        {
            "template": "Write out (in plain language or code) how you'd implement {concept} today.",
            "follow_up": "Now — what would you change if the requirements doubled in scale?",
            "hint": "Break it into steps. What's the first thing you'd do?",
        },
    ],
    "comparison": [
        {
            "template": "What is the difference between {concept} and the closest alternative you know?",
            "follow_up": "When would you choose {concept} over that alternative? Be specific.",
            "hint": "Think about: speed, complexity, use case, tradeoffs.",
        },
        {
            "template": "Someone says '{concept} and [alternative] are basically the same thing.' Are they right?",
            "follow_up": "Give me one case where confusing them would cause a real bug or problem.",
            "hint": "Find the one thing that makes {concept} unique.",
        },
    ],
    "debugging": [
        {
            "template": "Here is a scenario where {concept} is being misused. What's the mistake and how would you fix it?",
            "follow_up": "Why is that a common mistake? What mental model leads people there?",
            "hint": "Look for the assumption that is wrong, not just the line that is wrong.",
        },
        {
            "template": "A junior developer uses {concept} but the output is unexpected. Walk me through how you'd debug it.",
            "follow_up": "What tool or technique would have caught this before it reached production?",
            "hint": "Start by describing what the expected vs actual behavior is.",
        },
    ],
    "prediction": [
        {
            "template": "What will happen if you apply {concept} to [edge case input]? Walk me through it.",
            "follow_up": "Was that what you expected? Why or why not?",
            "hint": "Trace through the logic step by step before answering.",
        },
        {
            "template": "If {concept} were removed from [system/language/stack], what would break first?",
            "follow_up": "How would you work around that? What's the fallback?",
            "hint": "Think about what depends on {concept} to work.",
        },
    ],
    "design": [
        {
            "template": "Design a system that uses {concept} as a core building block. Walk me through your thinking.",
            "follow_up": "What are the top three risks in this design? How would you mitigate them?",
            "hint": "Start with the problem it solves, then the structure, then the tradeoffs.",
        },
        {
            "template": "If you had to teach {concept} to a junior developer through a code review, what would you show them?",
            "follow_up": "What's the one thing they'd most likely get wrong?",
            "hint": "Think about the most common misunderstanding around {concept}.",
        },
    ],
    "trap": [
        {
            "template": "Here is a statement about {concept}: [WRONG STATEMENT]. What is wrong with it?",
            "follow_up": "Correct. Now explain WHY people believe the wrong version.",
            "hint": "The mistake is subtle. Read it twice before answering.",
        },
        {
            "template": "A senior developer wrote this about {concept}: [PLAUSIBLE BUT WRONG]. Is it correct?",
            "follow_up": "Good catch. What is the correct version and why does the distinction matter?",
            "hint": "Check the edge cases. The general case may be fine but the edge case isn't.",
        },
    ],
}

# Difficulty → question types mapping
DIFFICULTY_TYPES = {
    1: ["recall"],
    2: ["recall", "application"],
    3: ["application", "comparison", "debugging"],
    4: ["comparison", "prediction", "design"],
    5: ["design", "trap", "prediction"],
}

# Mastery score → starting difficulty
SCORE_TO_DIFFICULTY = [
    (0.3,  1),
    (0.6,  2),
    (0.8,  3),
    (1.0,  4),
]


def _get_difficulty_for_score(score: float) -> int:
    for threshold, diff in SCORE_TO_DIFFICULTY:
        if score < threshold:
            return diff
    return 4


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_question_scaffold(concept: str, question_type: str,
                          difficulty: int = 2) -> dict:
    """Return a question scaffold dict for the given type and difficulty."""
    templates = TEMPLATES.get(question_type, TEMPLATES["recall"])
    # Alternate templates based on difficulty parity
    idx = (difficulty - 1) % len(templates)
    t = templates[idx]

    return {
        "type": question_type,
        "difficulty": difficulty,
        "concept": concept,
        "template": t["template"].replace("{concept}", concept),
        "follow_up_template": t["follow_up"].replace("{concept}", concept),
        "hint_template": t["hint"].replace("{concept}", concept),
        "expected_keywords": [concept.replace("_", " "), concept.replace("-", " ")],
    }


def get_progression(concept: str, mastery_score: float) -> list:
    """
    Return ordered list of 3–5 scaffolds for a concept,
    starting at the appropriate difficulty for the mastery score.
    Progresses: recall → application/comparison → design/trap.
    """
    start_diff = _get_difficulty_for_score(mastery_score)
    progression_types = ["recall", "application", "comparison", "design", "trap"]

    scaffolds = []
    for i, qtype in enumerate(progression_types):
        diff = min(5, start_diff + i)
        scaffolds.append(get_question_scaffold(concept, qtype, diff))
        if len(scaffolds) >= 5:
            break

    return scaffolds


def get_trap_question(concept: str, common_mistakes: list | None = None) -> dict:
    """Return a trap scaffold, optionally based on a known common mistake."""
    t = TEMPLATES["trap"][0]
    template = t["template"].replace("{concept}", concept)

    if common_mistakes:
        template = template.replace("[WRONG STATEMENT]",
                                    f'"{common_mistakes[0]}"')

    return {
        "type": "trap",
        "difficulty": 4,
        "concept": concept,
        "template": template,
        "follow_up_template": t["follow_up"].replace("{concept}", concept),
        "hint_template": t["hint"].replace("{concept}", concept),
        "expected_keywords": [concept],
    }


def get_feynman_scaffold(concept: str) -> dict:
    """Return scaffold for the Feynman explanation check."""
    return {
        "prompt_template": f"Explain {concept} to me as if I've never heard of it. "
                           "Use plain language — no jargon unless you define it.",
        "follow_up_template": "You said [X]. Can you give a concrete example of that?",
        "scoring_hints": [
            "Did they use plain language?",
            "Did they give at least one example?",
            "Did they identify what problem it solves?",
            "Did they avoid just reciting a definition?",
            "Could a complete beginner follow their explanation?",
        ],
    }


def get_confidence_prompt() -> str:
    """Return the standard confidence rating prompt."""
    return (
        "How confident are you in that answer? Rate yourself 1–5.\n"
        "(1 = guessing, 2 = not sure, 3 = pretty sure, "
        "4 = confident, 5 = absolutely certain)"
    )
