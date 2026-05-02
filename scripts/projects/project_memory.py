#!/usr/bin/env python3
"""
project_memory.py — Project state memory.
Tracks what has been built, what concepts were taught,
concept debt (used before taught), and the original vision.
"""

import sys
import json
import uuid
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from users.user_manager import get_user_data_dir

PROJECTS_DIR_NAME = "projects"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _projects_dir() -> Path:
    d = get_user_data_dir() / PROJECTS_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def _slug(name: str) -> str:
    return name.strip().lower().replace(" ", "-")[:40]


def _read(path: Path, default) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8")


# ---------------------------------------------------------------------------
# Project schema defaults
# ---------------------------------------------------------------------------

def _default_project(name: str, goal: str, stack: list,
                     subject: str) -> dict:
    return {
        "id": uuid.uuid4().hex[:8],
        "name": name,
        "slug": _slug(name),
        "goal": goal,
        "original_vision": goal,
        "subject": subject,
        "stack": stack,
        "created": datetime.now().isoformat(),
        "last_session": None,
        "status": "active",
        "sessions_count": 0,
        "milestones": [],
        "concepts_taught": [],
        "concepts_used_not_taught": [],   # concept debt
        "concepts_mastered_via_project": [],
        "decisions_made": [],
        "boilerplate_done": [],
        "user_wrote": [],                 # things user coded themselves
        "agent_wrote": [],                # boilerplate agent handled
        "commit_messages": [],
        "what_would_break": [],           # answers to that question
        "handoff_notes": [],
        "deploy_url": None,
        "completed": False,
        "completed_at": None
    }


# ---------------------------------------------------------------------------
# Project CRUD
# ---------------------------------------------------------------------------

def create_project(name: str, goal: str, stack: list,
                   subject: str) -> dict:
    """Create a new project and save it."""
    project = _default_project(name, goal, stack, subject)
    path = _projects_dir() / f"{project['slug']}.json"
    _write(path, project)
    return project


def load_project(slug: str) -> dict | None:
    path = _projects_dir() / f"{_slug(slug)}.json"
    return _read(path, None)


def save_project(project: dict) -> None:
    path = _projects_dir() / f"{project['slug']}.json"
    _write(path, project)


def list_projects(active_only: bool = True) -> list:
    projects = []
    for p in _projects_dir().glob("*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if active_only and not data.get("completed"):
                projects.append(data)
            elif not active_only:
                projects.append(data)
        except Exception:
            continue
    return sorted(projects, key=lambda x: x.get("last_session", ""),
                  reverse=True)


def get_active_project() -> dict | None:
    """Return most recently worked on active project."""
    projects = list_projects(active_only=True)
    return projects[0] if projects else None


# ---------------------------------------------------------------------------
# Concept tracking
# ---------------------------------------------------------------------------

def mark_concept_taught(project: dict, concept: str) -> dict:
    """Record that a concept was taught during this project."""
    if concept not in project["concepts_taught"]:
        project["concepts_taught"].append(concept)
    # Clear from debt if it was there
    if concept in project["concepts_used_not_taught"]:
        project["concepts_used_not_taught"].remove(concept)
    save_project(project)
    return project


def add_concept_debt(project: dict, concept: str) -> dict:
    """Concept was used in code before being fully taught."""
    if (concept not in project["concepts_used_not_taught"] and
            concept not in project["concepts_taught"]):
        project["concepts_used_not_taught"].append(concept)
    save_project(project)
    return project


def clear_concept_debt(project: dict, concept: str) -> dict:
    """Concept debt cleared — now taught properly."""
    if concept in project["concepts_used_not_taught"]:
        project["concepts_used_not_taught"].remove(concept)
    if concept not in project["concepts_taught"]:
        project["concepts_taught"].append(concept)
    save_project(project)
    return project


def get_concept_debt(project: dict) -> list:
    return project.get("concepts_used_not_taught", [])


def get_debt_summary(project: dict) -> str:
    debt = get_concept_debt(project)
    if not debt:
        return ""
    return (f"⚠️ Concept debt ({len(debt)} items): "
            f"{', '.join(debt)}. "
            f"These were used but not yet fully taught.")


# ---------------------------------------------------------------------------
# Decision tracking
# ---------------------------------------------------------------------------

def record_decision(project: dict, decision: str,
                    chosen: str, reason: str) -> dict:
    """Record an architecture/tech decision the user made."""
    project["decisions_made"].append({
        "decision": decision,
        "chosen": chosen,
        "reason": reason,
        "made_at": datetime.now().isoformat()
    })
    save_project(project)
    return project


def record_what_would_break(project: dict,
                             feature: str,
                             answer: str) -> dict:
    """Record user's answer to 'what would break this?'"""
    project["what_would_break"].append({
        "feature": feature,
        "answer": answer,
        "recorded_at": datetime.now().isoformat()
    })
    save_project(project)
    return project


# ---------------------------------------------------------------------------
# Code ownership tracking
# ---------------------------------------------------------------------------

def record_user_wrote(project: dict, description: str) -> dict:
    """Track what the user coded themselves."""
    project["user_wrote"].append({
        "description": description,
        "at": datetime.now().isoformat()
    })
    save_project(project)
    return project


def record_agent_wrote(project: dict, description: str) -> dict:
    """Track boilerplate the agent handled."""
    project["agent_wrote"].append({
        "description": description,
        "at": datetime.now().isoformat()
    })
    save_project(project)
    return project


def record_commit(project: dict, message: str) -> dict:
    """Store a commit message — user had to write and explain it."""
    project["commit_messages"].append({
        "message": message,
        "at": datetime.now().isoformat()
    })
    save_project(project)
    return project


# ---------------------------------------------------------------------------
# Vision anchor
# ---------------------------------------------------------------------------

def get_vision_reminder(project: dict) -> str:
    """Returns the original vision for anchoring mid-project."""
    return (f"Remember: you wanted to build '{project['original_vision']}'. "
            f"Does what you're doing right now serve that goal?")


def complete_project(project: dict,
                     deploy_url: str | None = None) -> dict:
    """Mark project as completed."""
    project["completed"] = True
    project["completed_at"] = datetime.now().isoformat()
    project["deploy_url"] = deploy_url
    save_project(project)
    return project


# ---------------------------------------------------------------------------
# Session update
# ---------------------------------------------------------------------------

def update_session(project: dict) -> dict:
    """Called at start of each project session."""
    project["last_session"] = datetime.now().isoformat()
    project["sessions_count"] = project.get("sessions_count", 0) + 1
    save_project(project)
    return project
