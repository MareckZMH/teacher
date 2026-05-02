#!/usr/bin/env python3
"""
project_orchestrator.py — Meta-orchestrator for project mode.
Discovers available skills, decides when to delegate vs teach,
manages energy-aware pacing, and coordinates the full project session.
"""

import sys
import json
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from projects.project_memory import (load_project, save_project,
                                      get_active_project, update_session)
from projects.milestone_tracker import (get_current_milestone,
                                         get_progress_map,
                                         get_deploy_reminder)
from projects.build_teach_loop import adjust_plan_for_energy

# ---------------------------------------------------------------------------
# Known skills that can be delegated to
# Known paths where skills might live across agents
# ---------------------------------------------------------------------------

SKILL_SEARCH_PATHS = [
    Path.home() / ".gemini" / "skills",
    Path.home() / ".claude" / "skills",
    Path(".github") / "skills",
    Path(".cursor") / "skills",
    Path(".agent") / "skills",
    Path(".vscode") / "skills",
]

# Maps project phases to skills that can help
PHASE_SKILL_MAP = {
    "brainstorm":      ["brainstorm", "ideation", "mindmap"],
    "ui_design":       ["frontend-design", "ui", "design"],
    "planning":        ["plan"],                # plan mode, not a skill
    "pdf_reading":     ["pdf-reader", "pdf", "document"],
    "code_review":     ["code-review", "review"],
    "research":        ["research", "web"],
    "data_analysis":   ["data-analysis", "data"],
    "documentation":   ["docs", "documentation"],
    "testing":         ["testing", "test"],
}

# Boilerplate tasks the agent handles with shell/write_file
BOILERPLATE_TASKS = {
    "folder_structure": "Create project folder structure",
    "package_json":     "Initialize package.json with npm init -y",
    "git_init":         "Initialize git repo with git init",
    "gitignore":        "Create .gitignore for the project stack",
    "css_reset":        "Add CSS reset/normalize",
    "index_html":       "Create index.html shell",
    "tsconfig":         "Create tsconfig.json",
    "env_example":      "Create .env.example template",
    "readme_init":      "Create initial README.md",
}


# ---------------------------------------------------------------------------
# Skills discovery
# ---------------------------------------------------------------------------

def discover_skills_from_paths() -> list:
    """
    Fallback skill discovery — scans known skill paths.
    Used when gemini skills list command is unavailable.
    Returns list of skill names found.
    """
    found = []
    for search_path in SKILL_SEARCH_PATHS:
        if search_path.exists():
            for item in search_path.iterdir():
                if item.is_dir() and (item / "SKILL.md").exists():
                    found.append(item.name)
    return list(set(found))


def parse_skills_list(cli_output: str) -> list:
    """
    Parse output of `gemini skills list` command.
    Agent runs shell tool and passes output here.
    Returns list of skill names.
    """
    skills = []
    for line in cli_output.splitlines():
        line = line.strip()
        # Skip empty lines and headers
        if not line or line.startswith("#") or line.startswith("─"):
            continue
        # Extract skill name (usually first word or after bullet)
        name = line.lstrip("•-* ").split()[0] if line.split() else ""
        if name and len(name) > 1:
            skills.append(name.lower())
    return list(set(skills))


def get_available_skills(cli_output: str | None = None) -> list:
    """
    Get all available skills. Uses CLI output if provided,
    falls back to path scanning. Always includes 'teacher' itself.
    """
    if cli_output:
        skills = parse_skills_list(cli_output)
    else:
        skills = discover_skills_from_paths()

    # Always ensure teacher is in the list
    if "teacher" not in skills:
        skills.append("teacher")

    return skills


def select_skill_for_phase(phase_type: str,
                            available_skills: list) -> str | None:
    """
    Find the best available skill for a project phase.
    Returns skill name or None if teacher handles it internally.
    """
    candidates = PHASE_SKILL_MAP.get(phase_type, [])
    for candidate in candidates:
        if any(candidate in s or s in candidate
               for s in available_skills):
            return candidate
    return None


def get_delegation_instruction(skill_name: str,
                                task: str,
                                context: str) -> str:
    """
    Returns the instruction for the agent to invoke another skill.
    Agent calls the skill — teacher stays in control of the session.
    """
    return (
        f"Invoke the '{skill_name}' skill for this task: {task}\n"
        f"Context to pass: {context}\n"
        f"After the skill completes, return here. "
        f"Teacher skill remains active."
    )


# ---------------------------------------------------------------------------
# Session orchestration
# ---------------------------------------------------------------------------

def open_project_session(project_slug: str,
                          skills_cli_output: str | None = None) -> dict:
    """
    Called at the start of every project mode session.
    Returns full session context for the agent.
    """
    project = load_project(project_slug)
    if not project:
        return {"error": f"Project '{project_slug}' not found."}

    project = update_session(project)
    available_skills = get_available_skills(skills_cli_output)
    current_milestone = get_current_milestone(project)
    progress_map = get_progress_map(project)
    deploy_reminder = get_deploy_reminder(
        project, project.get("sessions_count", 1)
    )

    return {
        "project": project,
        "available_skills": available_skills,
        "current_milestone": current_milestone,
        "progress_map": progress_map,
        "deploy_reminder": deploy_reminder,
        "session_number": project.get("sessions_count", 1),
        "concept_debt": project.get("concepts_used_not_taught", []),
        "vision_anchor": project.get("original_vision", "")
    }


def decide_session_plan(project: dict,
                         energy: int,
                         available_skills: list) -> dict:
    """
    Build the session plan based on energy, current phase,
    and available skills.
    """
    milestone = get_current_milestone(project)
    if not milestone:
        return {
            "action": "complete",
            "message": "All phases complete. Time to ship."
        }

    # Get phase concepts from scope
    from projects.project_scaffolder import load_scope
    scope = load_scope(project["slug"])
    phase_concepts = []
    if scope:
        for phase in scope.get("phases", []):
            if phase["number"] == milestone.get("number"):
                phase_concepts = phase.get("concepts_needed", [])
                break

    # Adjust for energy
    energy_plan = adjust_plan_for_energy(phase_concepts, energy)

    # Check concept debt — clear it before new material
    debt = project.get("concepts_used_not_taught", [])

    # Find delegatable tasks
    delegatable = {}
    for phase_type, candidates in PHASE_SKILL_MAP.items():
        skill = select_skill_for_phase(phase_type, available_skills)
        if skill:
            delegatable[phase_type] = skill

    return {
        "milestone": milestone,
        "phase_concepts": energy_plan["concepts_to_teach"],
        "mode": energy_plan["mode"],
        "energy_rationale": energy_plan["rationale"],
        "concept_debt_to_clear": debt[:2],  # max 2 debt items per session
        "delegatable_skills": delegatable,
        "max_new_concepts": energy_plan["max_new_concepts"]
    }


def get_session_opener(project: dict,
                        progress_map: str,
                        personality: str = "adaptive") -> str:
    """
    Returns the opening message for a project session.
    Shows progress, current focus, vision anchor.
    """
    sessions = project.get("sessions_count", 1)
    name = project["name"]
    vision = project.get("original_vision", "your project")

    openers = {
        "humorous": (
            f"Session {sessions}. '{name}' is not going to build itself.\n\n"
            f"{progress_map}\n\n"
            f"Remember: you wanted to build '{vision}'. "
            f"Let's make more of it real today."
        ),
        "strict": (
            f"Session {sessions} — '{name}'.\n\n"
            f"{progress_map}\n\n"
            f"Objective: advance to next milestone. Begin."
        ),
        "adaptive": (
            f"Session {sessions}. Welcome back to '{name}'.\n\n"
            f"{progress_map}\n\n"
            f"You wanted to build '{vision}'. "
            f"Let's continue."
        )
    }
    return openers.get(personality, openers["adaptive"])


def get_boilerplate_instruction(task_key: str) -> str:
    """
    Returns agent instruction for a boilerplate task.
    Agent uses shell/write_file tools — no teaching needed.
    """
    description = BOILERPLATE_TASKS.get(task_key, task_key)
    return (
        f"Handle boilerplate: {description}\n"
        f"Use your shell or write_file tool.\n"
        f"Tell the user what you did in one sentence. "
        f"Don't explain it unless they ask."
    )


def check_vision_drift(project: dict,
                        current_feature: str) -> str | None:
    """
    Check if current work is drifting from the original vision.
    Returns a reminder if drift detected, None otherwise.
    """
    vision = project.get("original_vision", "").lower()
    feature = current_feature.lower()

    # Simple heuristic — if feature is very far from vision keywords
    vision_words = set(vision.split())
    feature_words = set(feature.split())
    overlap = vision_words & feature_words

    if len(overlap) == 0 and len(vision_words) > 3:
        return (
            f"Quick check: '{current_feature}' — "
            f"does this serve your original goal of "
            f"'{project['original_vision']}'? "
            f"If yes, continue. If not, we should talk about it."
        )
    return None


# ---------------------------------------------------------------------------
# Project completion
# ---------------------------------------------------------------------------

def get_completion_checklist(project: dict) -> str:
    """
    Returns the pre-completion checklist.
    Makes sure nothing is left unexplained or unfinished.
    """
    debt = project.get("concepts_used_not_taught", [])
    no_deploy = not project.get("deploy_url")
    uncommitted = [m for m in project.get("milestones", [])
                   if m.get("status") == "done"
                   and not m.get("committed")]

    lines = ["📋 Pre-completion checklist:"]

    if debt:
        lines.append(f"❌ Concept debt uncleared: {', '.join(debt)}")
    else:
        lines.append("✅ No concept debt")

    if uncommitted:
        lines.append(
            f"❌ Uncommitted milestones: "
            f"{len(uncommitted)} phases not committed"
        )
    else:
        lines.append("✅ All milestones committed")

    if no_deploy:
        lines.append("❌ Project not deployed — it's not done until it's live")
    else:
        lines.append(f"✅ Deployed: {project['deploy_url']}")

    all_clear = not debt and not uncommitted and not no_deploy
    lines.append("")
    if all_clear:
        lines.append("All clear. Let's generate your completion report.")
    else:
        lines.append(
            "Fix the items above before we call this done."
        )

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI entry for agent to call
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    if "--active" in sys.argv:
        project = get_active_project()
        if project:
            print(f"active:{project['slug']}")
        else:
            print("none")
    elif "--skills" in sys.argv:
        # Read skills list from stdin
        cli_output = sys.stdin.read()
        skills = get_available_skills(cli_output)
        print(json.dumps(skills))
