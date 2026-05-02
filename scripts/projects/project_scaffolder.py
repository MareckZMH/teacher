#!/usr/bin/env python3
"""
project_scaffolder.py — Converts a user's goal into a structured
project plan with phases, milestones, and an honest scope assessment.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from users.user_manager import get_user_data_dir

# ---------------------------------------------------------------------------
# Project templates
# ---------------------------------------------------------------------------

PROJECT_TEMPLATES = {
    "portfolio": {
        "label": "Portfolio Website",
        "stack_default": ["HTML", "CSS", "JavaScript"],
        "phases": [
            {
                "number": 1,
                "title": "Structure & Semantic HTML",
                "concepts_needed": ["html_semantics", "document_structure",
                                    "accessibility_basics"],
                "boilerplate": ["folder structure", "index.html shell",
                                "CSS reset", "basic meta tags"],
                "user_builds": ["header markup", "nav structure",
                                "main sections"],
                "milestone": "Static structure renders in browser"
            },
            {
                "number": 2,
                "title": "Layout & Visual Design",
                "concepts_needed": ["css_flexbox", "css_grid",
                                    "responsive_design", "css_variables"],
                "boilerplate": ["normalize.css", "font imports"],
                "user_builds": ["hero section", "navigation styles",
                                "color system", "typography"],
                "milestone": "Responsive layout works on mobile and desktop"
            },
            {
                "number": 3,
                "title": "Projects Section",
                "concepts_needed": ["css_grid", "card_components",
                                    "hover_states", "image_optimization"],
                "boilerplate": ["placeholder images"],
                "user_builds": ["project cards", "grid layout",
                                "hover effects"],
                "milestone": "Projects grid displays with real content"
            },
            {
                "number": 4,
                "title": "Interactivity",
                "concepts_needed": ["dom_manipulation", "event_listeners",
                                    "css_transitions", "javascript_modules"],
                "boilerplate": ["script tag setup"],
                "user_builds": ["mobile menu toggle", "smooth scroll",
                                "animations"],
                "milestone": "Site feels interactive and alive"
            },
            {
                "number": 5,
                "title": "Contact & Forms",
                "concepts_needed": ["html_forms", "form_validation",
                                    "fetch_api", "error_handling"],
                "boilerplate": ["form service setup (formspree/netlify)"],
                "user_builds": ["contact form", "validation logic",
                                "submission feedback"],
                "milestone": "Contact form sends real messages"
            },
            {
                "number": 6,
                "title": "Deploy & Ship",
                "concepts_needed": ["git_basics", "deployment_concepts",
                                    "domain_basics", "performance_basics"],
                "boilerplate": ["git init", ".gitignore"],
                "user_builds": ["commit messages", "README",
                                "Netlify/Vercel config"],
                "milestone": "Site is live at a real URL"
            }
        ]
    },
    "rest_api": {
        "label": "REST API",
        "stack_default": ["Node.js", "Express", "JSON"],
        "phases": [
            {
                "number": 1,
                "title": "Server Foundation",
                "concepts_needed": ["http_basics", "node_modules",
                                    "express_setup", "routing_basics"],
                "boilerplate": ["package.json", "node_modules install",
                                "basic express setup"],
                "user_builds": ["first route", "middleware chain",
                                "error handler"],
                "milestone": "Server responds to GET requests"
            },
            {
                "number": 2,
                "title": "Data Layer",
                "concepts_needed": ["database_concepts", "crud_operations",
                                    "data_modeling", "validation"],
                "boilerplate": ["db connection setup", "ORM install"],
                "user_builds": ["data models", "CRUD routes",
                                "input validation"],
                "milestone": "Full CRUD working with persistent data"
            },
            {
                "number": 3,
                "title": "Authentication",
                "concepts_needed": ["auth_concepts", "jwt_tokens",
                                    "password_hashing", "middleware"],
                "boilerplate": ["bcrypt install", "jsonwebtoken install"],
                "user_builds": ["register endpoint", "login endpoint",
                                "auth middleware", "protected routes"],
                "milestone": "Users can register, login, access protected routes"
            },
            {
                "number": 4,
                "title": "Error Handling & Testing",
                "concepts_needed": ["error_handling_patterns",
                                    "http_status_codes", "api_testing"],
                "boilerplate": ["test runner setup"],
                "user_builds": ["error middleware", "status codes",
                                "basic tests"],
                "milestone": "API handles errors gracefully, tests pass"
            },
            {
                "number": 5,
                "title": "Deploy",
                "concepts_needed": ["environment_variables",
                                    "deployment_concepts", "security_basics"],
                "boilerplate": [".env setup", ".gitignore"],
                "user_builds": ["env config", "deploy config", "README"],
                "milestone": "API live and accessible"
            }
        ]
    },
    "mobile_app": {
        "label": "Mobile App (React Native / Expo)",
        "stack_default": ["React Native", "Expo", "TypeScript"],
        "phases": [
            {
                "number": 1,
                "title": "App Foundation",
                "concepts_needed": ["react_native_basics", "expo_setup",
                                    "component_model", "jsx"],
                "boilerplate": ["expo init", "folder structure",
                                "navigation install"],
                "user_builds": ["first screen", "basic component",
                                "navigation setup"],
                "milestone": "App runs on device/emulator with navigation"
            },
            {
                "number": 2,
                "title": "UI & Styling",
                "concepts_needed": ["stylesheet_api", "flexbox_native",
                                    "platform_specific", "safe_area"],
                "boilerplate": ["theme file", "common components"],
                "user_builds": ["main screen UI", "component styles",
                                "responsive layout"],
                "milestone": "App looks good on iOS and Android"
            },
            {
                "number": 3,
                "title": "State & Data",
                "concepts_needed": ["useState", "useEffect",
                                    "async_storage", "fetch_api"],
                "boilerplate": ["async-storage install"],
                "user_builds": ["state logic", "data fetching",
                                "local storage"],
                "milestone": "App loads, displays, and persists data"
            },
            {
                "number": 4,
                "title": "Device Features",
                "concepts_needed": ["expo_apis", "permissions",
                                    "camera_basics", "notifications"],
                "boilerplate": ["permission setup"],
                "user_builds": ["device feature integration",
                                "permission flow"],
                "milestone": "App uses at least one device feature"
            },
            {
                "number": 5,
                "title": "Ship",
                "concepts_needed": ["app_config", "build_process",
                                    "store_concepts"],
                "boilerplate": ["app.json config", "assets setup"],
                "user_builds": ["app icon", "splash screen",
                                "build config"],
                "milestone": "App builds successfully for distribution"
            }
        ]
    },
    "data_dashboard": {
        "label": "Data Dashboard",
        "stack_default": ["Python", "pandas", "matplotlib"],
        "phases": [
            {
                "number": 1,
                "title": "Data Loading & Exploration",
                "concepts_needed": ["pandas_basics", "data_types",
                                    "dataframe_operations", "csv_handling"],
                "boilerplate": ["requirements.txt", "notebook setup"],
                "user_builds": ["data loader", "basic exploration",
                                "data summary"],
                "milestone": "Data loaded and understood"
            },
            {
                "number": 2,
                "title": "Cleaning & Transformation",
                "concepts_needed": ["missing_data", "data_types_conversion",
                                    "groupby", "aggregation"],
                "boilerplate": [],
                "user_builds": ["cleaning pipeline", "transformations",
                                "derived columns"],
                "milestone": "Clean dataset ready for visualization"
            },
            {
                "number": 3,
                "title": "Visualization",
                "concepts_needed": ["matplotlib_basics", "chart_types",
                                    "visual_best_practices", "color_theory"],
                "boilerplate": ["plot config"],
                "user_builds": ["main charts", "layout", "styling"],
                "milestone": "Key insights visualized clearly"
            },
            {
                "number": 4,
                "title": "Dashboard Assembly",
                "concepts_needed": ["dashboard_design", "interactivity",
                                    "layout_concepts"],
                "boilerplate": ["dashboard framework setup"],
                "user_builds": ["dashboard layout", "interactive filters",
                                "final polish"],
                "milestone": "Dashboard deployable and readable"
            }
        ]
    },
    "custom": {
        "label": "Custom Project",
        "stack_default": [],
        "phases": []   # Built dynamically from user's goal
    }
}

# Concepts that map to each stack
STACK_CONCEPT_MAP = {
    "react": ["jsx", "components", "props", "state", "hooks", "useEffect",
              "context", "routing"],
    "react native": ["rn_components", "stylesheet_api", "flexbox_native",
                     "navigation", "expo_apis"],
    "python": ["functions", "classes", "modules", "error_handling",
               "file_io", "libraries"],
    "javascript": ["dom_manipulation", "async_await", "fetch_api",
                   "es6_features", "modules"],
    "typescript": ["types", "interfaces", "generics", "type_guards"],
    "node": ["commonjs", "npm", "event_loop", "streams"],
    "css": ["box_model", "flexbox", "grid", "responsive_design",
            "css_variables"],
    "sql": ["select", "joins", "aggregation", "indexes", "transactions"],
}


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

def detect_template(goal: str, stack: list) -> str:
    """Detect best project template from goal description."""
    goal_lower = goal.lower()
    stack_lower = [s.lower() for s in stack]

    if any(w in goal_lower for w in ["portfolio", "personal site",
                                      "my website"]):
        return "portfolio"
    if any(w in goal_lower for w in ["api", "backend", "server",
                                      "rest", "endpoint"]):
        return "rest_api"
    if any(w in goal_lower for w in ["mobile", "app", "expo",
                                      "react native"]):
        return "mobile_app"
    if any(w in goal_lower for w in ["dashboard", "data", "analytics",
                                      "visualization", "chart"]):
        return "data_dashboard"
    return "custom"


def get_concepts_for_stack(stack: list) -> list:
    """Return all concepts needed for a given tech stack."""
    concepts = []
    for tech in stack:
        tech_lower = tech.lower()
        for key, vals in STACK_CONCEPT_MAP.items():
            if key in tech_lower:
                concepts.extend(vals)
    return list(set(concepts))


def assess_scope(goal: str, stack: list,
                 user_concept_data: dict) -> dict:
    """
    Honestly assess what the project requires vs what user knows.
    user_concept_data: dict of concept_name → mastery_score (0-1)
    """
    template_key = detect_template(goal, stack)
    template = PROJECT_TEMPLATES.get(template_key,
                                     PROJECT_TEMPLATES["custom"])

    all_concepts = []
    for phase in template["phases"]:
        all_concepts.extend(phase.get("concepts_needed", []))
    all_concepts.extend(get_concepts_for_stack(stack))
    all_concepts = list(set(all_concepts))

    known = []
    partial = []
    unknown = []
    hardest = None
    hardest_score = 1.0

    for concept in all_concepts:
        score = user_concept_data.get(concept, 0.0)
        if score >= 0.7:
            known.append((concept, score))
        elif score >= 0.3:
            partial.append((concept, score))
        else:
            unknown.append((concept, score))
            if score < hardest_score:
                hardest_score = score
                hardest = concept

    total = len(all_concepts)
    known_pct = round(len(known) / total * 100) if total > 0 else 0

    # Estimate sessions
    concepts_to_teach = len(partial) + len(unknown)
    estimated_sessions = max(len(template["phases"]),
                             concepts_to_teach // 2 + len(template["phases"]))

    return {
        "template": template_key,
        "total_concepts": total,
        "known": [c for c, _ in known],
        "partial": [c for c, _ in partial],
        "unknown": [c for c, _ in unknown],
        "readiness_percent": known_pct,
        "hardest_concept": hardest,
        "estimated_sessions": estimated_sessions,
        "phases": template["phases"],
        "honest_assessment": _build_assessment(
            goal, known_pct, hardest,
            estimated_sessions, template["phases"]
        )
    }


def _build_assessment(goal: str, readiness: int,
                      hardest: str | None,
                      sessions: int, phases: list) -> str:
    """Build the honest scope assessment message."""
    phase_names = [p["title"] for p in phases]
    phases_str = " → ".join(phase_names) if phase_names else "custom phases"

    lines = [
        f"Here's what building '{goal}' actually requires:",
        f"",
        f"Your readiness: {readiness}% of needed concepts",
        f"Estimated sessions: {sessions}",
        f"Project phases: {phases_str}",
    ]

    if hardest:
        lines.append(f"Hardest part for you: {hardest} "
                     f"(you have little or no foundation here)")

    if readiness >= 70:
        lines.append("You're well prepared. "
                     "This will be challenging but achievable.")
    elif readiness >= 40:
        lines.append("You have a foundation. "
                     "Expect real struggle — that's where the learning is.")
    else:
        lines.append("You're starting from scratch on most of this. "
                     "That's fine — we build from the ground up. "
                     "Be realistic about the time commitment.")

    lines.append("")
    lines.append("Do you want to commit to this project?")
    return "\n".join(lines)


def build_phase_plan(scope: dict) -> list:
    """
    Build the full phase plan from scope assessment.
    Returns ordered list of phases with boilerplate/user_builds split.
    """
    return scope.get("phases", [])


def get_phase_intro(phase: dict, project_name: str) -> str:
    """Returns the intro message for starting a new phase."""
    boilerplate = phase.get("boilerplate", [])
    user_builds = phase.get("user_builds", [])

    lines = [
        f"📍 Phase {phase['number']}: {phase['title']}",
        f"",
        f"I'll handle: {', '.join(boilerplate) if boilerplate else 'nothing — you build it all'}",
        f"You build: {', '.join(user_builds)}",
        f"",
        f"Milestone: {phase.get('milestone', 'Phase complete')}",
        f"",
        f"Concepts you'll need: "
        f"{', '.join(phase.get('concepts_needed', []))}",
        f"",
        f"Ready to start Phase {phase['number']}?"
    ]
    return "\n".join(lines)


def save_scope(project_slug: str, scope: dict) -> None:
    """Save scope assessment alongside project file."""
    d = get_user_data_dir() / "projects"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{project_slug}_scope.json"
    path.write_text(json.dumps(scope, indent=2, ensure_ascii=False),
                    encoding="utf-8")


def load_scope(project_slug: str) -> dict | None:
    path = get_user_data_dir() / "projects" / f"{project_slug}_scope.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
