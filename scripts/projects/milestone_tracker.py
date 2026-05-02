#!/usr/bin/env python3
"""
milestone_tracker.py — Tracks project milestones, shows progress map,
manages the visible momentum of the build.
"""

import sys
import json
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from projects.project_memory import load_project, save_project


# ---------------------------------------------------------------------------
# Milestone schema
# ---------------------------------------------------------------------------

def _default_milestone(number: int, title: str,
                        description: str) -> dict:
    return {
        "number": number,
        "title": title,
        "description": description,
        "status": "pending",      # pending | in_progress | done
        "started_at": None,
        "completed_at": None,
        "concepts_taught": [],
        "user_built": [],
        "session_number": None,
        "can_explain": False,     # user passed "I could explain this" test
        "what_breaks": None,      # answer to "what would break this?"
        "committed": False        # git commit done
    }


# ---------------------------------------------------------------------------
# Milestone management
# ---------------------------------------------------------------------------

def add_milestone(project: dict, title: str,
                  description: str) -> dict:
    """Add a milestone to the project."""
    number = len(project.get("milestones", [])) + 1
    milestone = _default_milestone(number, title, description)
    project.setdefault("milestones", []).append(milestone)
    save_project(project)
    return project


def init_milestones_from_phases(project: dict,
                                phases: list) -> dict:
    """Initialize milestones from phase plan."""
    project["milestones"] = []
    for phase in phases:
        m = _default_milestone(
            phase["number"],
            phase["title"],
            phase.get("milestone", f"Phase {phase['number']} complete")
        )
        project["milestones"].append(m)
    save_project(project)
    return project


def start_milestone(project: dict, number: int,
                    session_number: int) -> dict:
    """Mark a milestone as in progress."""
    for m in project.get("milestones", []):
        if m["number"] == number:
            m["status"] = "in_progress"
            m["started_at"] = datetime.now().isoformat()
            m["session_number"] = session_number
            break
    save_project(project)
    return project


def complete_milestone(project: dict, number: int,
                       can_explain: bool = False,
                       what_breaks: str | None = None,
                       committed: bool = False) -> dict:
    """Mark a milestone as done."""
    for m in project.get("milestones", []):
        if m["number"] == number:
            m["status"] = "done"
            m["completed_at"] = datetime.now().isoformat()
            m["can_explain"] = can_explain
            m["what_breaks"] = what_breaks
            m["committed"] = committed
            break
    save_project(project)
    return project


def get_current_milestone(project: dict) -> dict | None:
    """Return the current in-progress or next pending milestone."""
    for m in project.get("milestones", []):
        if m["status"] == "in_progress":
            return m
    for m in project.get("milestones", []):
        if m["status"] == "pending":
            return m
    return None


def get_completed_milestones(project: dict) -> list:
    return [m for m in project.get("milestones", [])
            if m["status"] == "done"]


def all_milestones_done(project: dict) -> bool:
    milestones = project.get("milestones", [])
    return bool(milestones) and all(
        m["status"] == "done" for m in milestones
    )


# ---------------------------------------------------------------------------
# Progress map
# ---------------------------------------------------------------------------

def get_progress_map(project: dict) -> str:
    """
    Returns the visual progress map shown at every session start.
    Example:
    📚 Portfolio Project — Session 3
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    ✅ Phase 1: Structure & Layout
    ✅ Phase 2: Navigation
    🔄 Phase 3: Hero Section (in progress)
    ⬜ Phase 4: Projects Grid
    ⬜ Phase 5: Contact Form
    ⬜ Phase 6: Deploy
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    You've built 40% of this. 3 sessions to go.
    """
    milestones = project.get("milestones", [])
    if not milestones:
        return f"📚 {project['name']} — No milestones defined yet."

    total = len(milestones)
    done = len([m for m in milestones if m["status"] == "done"])
    pct = round(done / total * 100) if total > 0 else 0
    remaining = total - done
    sessions = project.get("sessions_count", 1)

    lines = [
        f"📚 {project['name']} — Session {sessions}",
        "━" * 44,
    ]

    for m in milestones:
        if m["status"] == "done":
            icon = "✅"
            suffix = ""
        elif m["status"] == "in_progress":
            icon = "🔄"
            suffix = " (in progress)"
        else:
            icon = "⬜"
            suffix = ""
        lines.append(f"{icon} Phase {m['number']}: {m['title']}{suffix}")

    lines.append("━" * 44)

    if done == 0:
        lines.append("Starting fresh. Let's build.")
    elif done == total:
        lines.append("🎉 All phases complete. Ready to ship.")
    else:
        lines.append(
            f"You've built {pct}% of this. "
            f"{remaining} phase{'s' if remaining > 1 else ''} to go."
        )

    # Concept debt warning
    debt = project.get("concepts_used_not_taught", [])
    if debt:
        lines.append(
            f"⚠️  Concept debt: {', '.join(debt[:3])}"
            + (" + more" if len(debt) > 3 else "")
        )

    return "\n".join(lines)


def get_milestone_intro(milestone: dict) -> str:
    """Short intro when starting a new milestone."""
    return (
        f"📍 Starting Phase {milestone['number']}: "
        f"{milestone['title']}\n"
        f"Goal: {milestone['description']}"
    )


def get_milestone_complete_message(milestone: dict,
                                   personality: str = "adaptive") -> str:
    """Celebration message when a milestone ships."""
    msgs = {
        "humorous": (
            f"✅ Phase {milestone['number']} done. "
            f"'{milestone['title']}' is real now. "
            f"It exists. You made it exist. "
            f"Briefly celebrate, then we keep going."
        ),
        "strict": (
            f"Phase {milestone['number']} complete. "
            f"'{milestone['title']}' — milestone achieved. "
            f"Moving to next phase."
        ),
        "adaptive": (
            f"✅ '{milestone['title']}' is done. "
            f"That's a real, working piece of your project. "
            f"Take a second to appreciate that — then we continue."
        )
    }
    return msgs.get(personality, msgs["adaptive"])


# ---------------------------------------------------------------------------
# Ship it pressure
# ---------------------------------------------------------------------------

def get_deploy_reminder(project: dict, sessions_done: int) -> str | None:
    """
    Returns a deploy reminder if the project is close to done
    and hasn't been deployed yet.
    """
    if project.get("deploy_url"):
        return None
    milestones = project.get("milestones", [])
    if not milestones:
        return None
    total = len(milestones)
    done = len([m for m in milestones if m["status"] == "done"])

    # Last phase or 80%+ done
    if done >= total - 1 or (total > 0 and done / total >= 0.8):
        return (
            "🚀 This project needs to ship. "
            "A project that never deploys never really exists. "
            "Deploy is the last phase — we're not done until it's live."
        )
    return None


# ---------------------------------------------------------------------------
# Completion stats
# ---------------------------------------------------------------------------

def get_completion_stats(project: dict) -> dict:
    """Stats for the completion report."""
    milestones = project.get("milestones", [])
    done = [m for m in milestones if m["status"] == "done"]
    explained = [m for m in done if m.get("can_explain")]
    committed = [m for m in done if m.get("committed")]

    return {
        "total_phases": len(milestones),
        "phases_done": len(done),
        "phases_explained": len(explained),
        "phases_committed": len(committed),
        "sessions": project.get("sessions_count", 0),
        "user_wrote_count": len(project.get("user_wrote", [])),
        "agent_wrote_count": len(project.get("agent_wrote", [])),
        "decisions_made": len(project.get("decisions_made", [])),
        "concepts_taught": len(project.get("concepts_taught", [])),
        "concept_debt_cleared": (
            len(project.get("concepts_taught", [])) -
            len(project.get("concepts_used_not_taught", []))
        )
    }
