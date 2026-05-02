#!/usr/bin/env python3
"""
build_teach_loop.py — The core decision engine for project mode.
Decides at every step: teach / build / review / delegate to another skill.
Manages intentional struggle points, architecture decisions, rubber duck mode,
show-don't-tell mechanics, and the "I could explain this" test.
"""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from projects.project_memory import (load_project, save_project,
                                      record_user_wrote, record_agent_wrote,
                                      add_concept_debt, mark_concept_taught,
                                      record_decision,
                                      record_what_would_break)

# ---------------------------------------------------------------------------
# Action types
# ---------------------------------------------------------------------------

ACTIONS = {
    "TEACH":      "teach",       # open Socratic loop for this concept
    "BUILD":      "build",       # user builds this themselves
    "REVIEW":     "review",      # code review after user builds
    "DELEGATE":   "delegate",    # call another skill/tool
    "BOILERPLATE": "boilerplate", # agent handles this
    "DEBATE":     "debate",      # open debate mode on this concept
    "RUBBER_DUCK": "rubber_duck", # user explains their thinking first
    "DECISION":   "decision",    # architecture decision point
    "EXPLAIN_TEST": "explain_test", # "I could explain this" test
    "COMMIT":     "commit",      # time to commit + write message
    "WHAT_BREAKS": "what_breaks", # "what would break this?" question
}

# Concepts that are always boilerplate — agent handles
ALWAYS_BOILERPLATE = [
    "package.json", "node_modules", "folder_structure",
    "git_init", "gitignore", "css_reset", "normalize_css",
    "font_imports", "meta_tags", "eslint_config",
    "prettier_config", "tsconfig", "webpack_config",
    "babel_config", "docker_setup", "ci_setup"
]

# Struggle points — always user-owned, never agent-handled
ALWAYS_USER_BUILDS = [
    "first_component", "first_route", "first_query",
    "first_api_call", "first_test", "auth_logic",
    "state_management", "error_handling", "main_ui",
    "core_algorithm", "data_model"
]


# ---------------------------------------------------------------------------
# Core decision logic
# ---------------------------------------------------------------------------

def decide_action(concept: str,
                  user_mastery: float,
                  is_boilerplate: bool,
                  project: dict,
                  phase_concepts_taught: list) -> dict:
    """
    Given a concept and context, decide what action to take.
    Returns action dict with type, rationale, and instructions for agent.
    """
    concept_lower = concept.lower().replace(" ", "_")

    # Boilerplate — agent handles it
    if is_boilerplate or any(b in concept_lower
                              for b in ALWAYS_BOILERPLATE):
        return {
            "action": ACTIONS["BOILERPLATE"],
            "concept": concept,
            "rationale": "This is setup/config — not a learning opportunity.",
            "agent_instruction": (
                f"Handle {concept} as boilerplate. "
                f"Do it efficiently. Don't explain unless asked. "
                f"Tell the user what you did in one sentence."
            )
        }

    # User has mastered this — build directly, review after
    if user_mastery >= 0.81:
        return {
            "action": ACTIONS["BUILD"],
            "concept": concept,
            "rationale": "User has mastered this concept. Let them build.",
            "agent_instruction": (
                f"User knows {concept}. Tell them to implement it. "
                f"Don't explain. After they write it, run a code review."
            ),
            "follow_up": ACTIONS["REVIEW"]
        }

    # User has partial knowledge — rubber duck first
    if 0.4 <= user_mastery < 0.81:
        return {
            "action": ACTIONS["RUBBER_DUCK"],
            "concept": concept,
            "rationale": "User has partial knowledge. Make them think first.",
            "agent_instruction": (
                f"Before explaining {concept}, ask: "
                f"'Tell me what you think needs to happen here. "
                f"Walk me through your thinking.' "
                f"Only intervene if they get stuck."
            ),
            "follow_up": ACTIONS["BUILD"]
        }

    # Concept already taught this phase — build it
    if concept in phase_concepts_taught:
        return {
            "action": ACTIONS["BUILD"],
            "concept": concept,
            "rationale": "Already taught this session. Time to apply it.",
            "agent_instruction": (
                f"You already taught {concept} this session. "
                f"Now make the user implement it without reference. "
                f"No looking back at the explanation."
            ),
            "follow_up": ACTIONS["REVIEW"]
        }

    # Unknown concept — teach it first
    return {
        "action": ACTIONS["TEACH"],
        "concept": concept,
        "rationale": "User doesn't know this yet. Teach before building.",
        "agent_instruction": (
            f"Open a Socratic teaching loop for {concept}. "
            f"Use the teacher skill's standard loop. "
            f"After mastery confirmed, close the loop "
            f"and have the user implement it immediately."
        ),
        "follow_up": ACTIONS["BUILD"]
    }


def is_architecture_decision(step: str,
                               options: list) -> bool:
    """Returns True if this step involves a meaningful tech choice."""
    decision_keywords = [
        "vs", "or", "choose", "which", "option",
        "approach", "pattern", "strategy"
    ]
    return len(options) >= 2 and any(
        kw in step.lower() for kw in decision_keywords
    )


def build_decision_prompt(concept: str, options: list,
                           tradeoffs: dict) -> str:
    """
    Returns the decision prompt for the user.
    Agent delivers this — user must choose and justify.
    """
    lines = [
        f"🤔 Architecture decision: {concept}",
        "",
        "You have two approaches. You choose.",
        ""
    ]
    for i, option in enumerate(options[:2], 1):
        trade = tradeoffs.get(option, {})
        pros = trade.get("pros", ["simpler"])
        cons = trade.get("cons", ["limited"])
        lines.append(f"Option {i}: {option}")
        lines.append(f"  Pros: {', '.join(pros)}")
        lines.append(f"  Cons: {', '.join(cons)}")
        lines.append("")

    lines.append(
        "Which do you choose? Answer in two sentences: "
        "what you choose and why."
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Show don't tell — make them type it
# ---------------------------------------------------------------------------

def get_show_then_delete_instruction(concept: str,
                                      example_code: str) -> str:
    """
    Returns instruction for the show-don't-tell mechanic.
    Agent shows a minimal example, then the user must write from memory.
    """
    return (
        f"Show this minimal example of {concept}:\n\n"
        f"```\n{example_code}\n```\n\n"
        f"Then say: 'Read this carefully. Understand it. "
        f"Now I'm going to remove it.'\n"
        f"Then say: 'Now write it yourself — from memory. "
        f"No reference. No copy-paste. "
        f"What you just understood, in your own hands.'"
    )


# ---------------------------------------------------------------------------
# What would break this
# ---------------------------------------------------------------------------

def get_what_breaks_prompt(feature: str) -> str:
    """Returns the 'what would break this' question."""
    return (
        f"Before we move on — one question about what you just built.\n\n"
        f"What would break '{feature}'?\n\n"
        f"Think about: bad input, network failure, edge cases, "
        f"concurrent users, empty states. "
        f"Name at least two things."
    )


def evaluate_what_breaks_answer(answer: str) -> dict:
    """Score the user's answer to 'what would break this'."""
    words = answer.split()
    # Look for multiple items
    has_multiple = any(w in answer.lower() for w in
                       ["and", "also", "another", "second",
                        "additionally", "plus"])
    mentions_edge = any(w in answer.lower() for w in
                        ["empty", "null", "undefined", "edge",
                         "invalid", "missing", "concurrent",
                         "network", "timeout", "fail"])

    score = 0.0
    if len(words) >= 20:
        score += 0.3
    if has_multiple:
        score += 0.4
    if mentions_edge:
        score += 0.3

    return {
        "score": min(1.0, score),
        "good": score >= 0.6,
        "feedback": (
            "Good engineering thinking. You're not just building — "
            "you're thinking about failure modes."
            if score >= 0.6 else
            "Think deeper. What if the data is empty? "
            "What if the network drops? What if two users do this at once?"
        )
    }


# ---------------------------------------------------------------------------
# Rubber duck mode
# ---------------------------------------------------------------------------

def get_rubber_duck_prompt(problem: str) -> str:
    """Returns the rubber duck prompt for when user is stuck."""
    return (
        f"Before any hints — explain to me what you think should happen.\n\n"
        f"Walk me through '{problem}' step by step "
        f"as if I've never seen your code.\n\n"
        f"Start with: 'When X happens, I expect...'"
    )


def did_user_solve_it(explanation: str) -> bool:
    """
    Heuristic: did the user solve the problem while explaining?
    Look for realization signals.
    """
    realization_signals = [
        "oh", "wait", "actually", "i think i see",
        "so that means", "that's why", "i get it",
        "never mind", "i figured", "found it"
    ]
    text = explanation.lower()
    return any(signal in text for signal in realization_signals)


# ---------------------------------------------------------------------------
# I could explain this test
# ---------------------------------------------------------------------------

def get_explain_test_prompt(concept: str, feature: str) -> str:
    """
    Returns the 'I could explain this' test prompt.
    Run after every completed feature.
    """
    return (
        f"Last check before we move on.\n\n"
        f"Could you explain how '{feature}' works to a junior developer "
        f"who has never seen {concept}?\n\n"
        f"Try it. One paragraph. Plain language."
    )


def evaluate_explain_test(explanation: str,
                           concept: str) -> dict:
    """Score the explain test."""
    words = explanation.split()
    text_lower = explanation.lower()

    length_ok = len(words) >= 30
    has_example = any(s in text_lower for s in
                      ["example", "like", "for instance",
                       "imagine", "suppose"])
    mentions_concept = concept.lower().replace("_", " ") in text_lower
    plain_language = len([w for w in words if len(w) > 10]) / max(len(words), 1) < 0.3

    score = sum([
        0.3 if length_ok else 0.0,
        0.25 if has_example else 0.0,
        0.25 if mentions_concept else 0.0,
        0.2 if plain_language else 0.0
    ])

    passed = score >= 0.6

    return {
        "score": round(score, 2),
        "passed": passed,
        "feedback": (
            "You understand this well enough to teach it. "
            "We can move on."
            if passed else
            "The explanation isn't clear enough yet. "
            "Try again — simpler language, concrete example."
        )
    }


# ---------------------------------------------------------------------------
# Version control teaching
# ---------------------------------------------------------------------------

def get_commit_prompt(feature: str) -> str:
    """
    Returns the commit prompt.
    User must write AND explain the commit message.
    """
    return (
        f"'{feature}' is working. Time to commit.\n\n"
        f"Write a commit message that:\n"
        f"1. Says what changed (not 'update files')\n"
        f"2. Says why it matters\n\n"
        f"Format: verb + what + why\n"
        f"Example: 'Add hero section layout — establishes visual hierarchy'\n\n"
        f"Your commit message:"
    )


def evaluate_commit_message(message: str) -> dict:
    """Score the commit message quality."""
    words = message.split()
    has_verb = words[0].lower() in [
        "add", "fix", "update", "remove", "refactor",
        "implement", "create", "build", "improve", "extract"
    ] if words else False
    has_why = any(w in message.lower() for w in
                  ["so", "because", "allows", "enables",
                   "—", "-", "to ", "for "])
    length_ok = 5 <= len(words) <= 20

    good = has_verb and length_ok
    return {
        "good": good,
        "has_why": has_why,
        "feedback": (
            "Good commit message."
            if good else
            "Commit messages need a verb and what changed. "
            "Not 'stuff' or 'update'. Be specific."
        )
    }


# ---------------------------------------------------------------------------
# Energy-aware pacing
# ---------------------------------------------------------------------------

def adjust_plan_for_energy(phase_concepts: list,
                            energy: int) -> dict:
    """
    Adjusts the session plan based on user's energy level.
    Returns modified plan and rationale.
    """
    if energy <= 2:
        # Low energy — lighter session
        return {
            "concepts_to_teach": [],
            "mode": "review_only",
            "rationale": (
                "Low energy. We're doing review only today. "
                "No new concepts — consolidate what you have."
            ),
            "max_new_concepts": 0
        }
    elif energy == 3:
        return {
            "concepts_to_teach": phase_concepts[:2],
            "mode": "normal",
            "rationale": "Normal energy. Standard session.",
            "max_new_concepts": 2
        }
    else:
        # High energy — push harder
        return {
            "concepts_to_teach": phase_concepts,
            "mode": "intensive",
            "rationale": (
                "High energy. We're pushing today. "
                "More concepts, harder questions, possible debate."
            ),
            "max_new_concepts": len(phase_concepts)
        }


# ---------------------------------------------------------------------------
# Handoff readiness
# ---------------------------------------------------------------------------

def get_handoff_prompt(project_name: str) -> str:
    """
    Returns the handoff readiness question.
    For advanced users — forces documentation thinking.
    """
    return (
        f"Handoff question:\n\n"
        f"If you had to give '{project_name}' to another developer "
        f"tomorrow and they had never seen it — "
        f"what would they need to know?\n\n"
        f"Think about: architecture decisions you made, "
        f"gotchas in the code, why things are structured the way they are, "
        f"what's not finished yet."
    )
