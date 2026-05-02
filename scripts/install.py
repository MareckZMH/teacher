#!/usr/bin/env python3
"""
Teacher Skill — Universal Installer.
Detects the running AI agent and installs to the appropriate directory.
Handles dependencies and initializes local data structures.
"""

import os
import json
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TEACHER_DATA_DIR = Path.home() / ".gemini" / "teacher"
SESSIONS_DIR = Path.home() / "teacher-sessions"

AGENT_MAP = {
    "gemini-cli": "~/.gemini/skills/teacher",
    "claude-code": "~/.claude/skills/teacher",
    "copilot": ".github/skills/teacher",
    "cursor": ".cursor/skills/teacher",
    "universal": ".agent/skills/teacher"
}

def detect_agent() -> str:
    """Detects which agent is running based on environment and filesystem signals."""
    if os.environ.get("GEMINI_CLI") or (Path.home() / ".gemini").exists():
        return "gemini-cli"
    if os.environ.get("CLAUDE_CODE") or (Path.home() / ".claude").exists():
        return "claude-code"
    if (Path.cwd() / ".cursor").exists():
        return "cursor"
    if (Path.cwd() / ".github").exists():
        return "copilot"
    return "universal"

def get_install_path(agent: str) -> Path:
    """Returns the resolved install path for the detected agent."""
    path_str = AGENT_MAP.get(agent, ".agent/skills/teacher")
    return Path(os.path.expanduser(path_str)).resolve()

def install_dependencies():
    """Install required Python packages and check for npm/mermaid."""
    print("📦 Installing Python dependencies (pypdf, pdfplumber)...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pypdf", "pdfplumber"])
        print("✅ Python dependencies installed.")
    except Exception as e:
        print(f"⚠️ Failed to install Python dependencies automatically: {e}")

    # Optional NPM/Mermaid check
    print("🔍 Checking for Node.js/NPM (optional, for diagrams)...")
    try:
        subprocess.check_call(["npm", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("✅ NPM found. To enable local diagram rendering, run: npm install")
    except Exception:
        print("ℹ️ NPM not found. (Optional) Diagrams will still show as text code blocks.")

def install(agent_name: str | None = None) -> None:
    """Main install entry point."""
    if not agent_name or agent_name == "auto":
        agent_name = detect_agent()
    
    install_path = get_install_path(agent_name)
    print(f"🎓 Installing Teacher Skill for [{agent_name}]...")
    print(f"📍 Install path: {install_path}")
    
    # 1. Install dependencies
    install_dependencies()

    # 2. Create data directories
    dirs = [
        TEACHER_DATA_DIR, 
        TEACHER_DATA_DIR / "sessions", 
        TEACHER_DATA_DIR / "subjects", 
        TEACHER_DATA_DIR / "books", 
        TEACHER_DATA_DIR / "courses",
        TEACHER_DATA_DIR / "homework",
        TEACHER_DATA_DIR / "submissions",
        TEACHER_DATA_DIR / "exams",
        TEACHER_DATA_DIR / "concept_graphs",
        TEACHER_DATA_DIR / "reminders",
        TEACHER_DATA_DIR / "plugins",
        TEACHER_DATA_DIR / "users",
        TEACHER_DATA_DIR / "users" / "default",
        TEACHER_DATA_DIR / "portfolio",
        TEACHER_DATA_DIR / "projects",
        SESSIONS_DIR,
        Path.home() / ".agent" / "teacher" / "submissions"
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # 3. Create default data files
    files = {
        TEACHER_DATA_DIR / "profile.json": {
            "name": "",
            "preferred_language": "en",
            "learning_style": "",
            "pace": "normal",
            "first_session": None,
            "total_sessions": 0,
            "subjects_studied": []
        },
        TEACHER_DATA_DIR / "spaced_repetition.json": {"queue": []},
        TEACHER_DATA_DIR / "parenthesis_state.json": {
            "active": False,
            "opened_at": None,
            "pre_lesson_context": None,
            "lesson_concept": None,
            "lesson_subject": None,
            "session_id": None
        },
        TEACHER_DATA_DIR / "submissions" / "log.json": {"submissions": []},
    }

    for path, default in files.items():
        if not path.exists():
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(default, f, indent=2, ensure_ascii=False)

    print(f"✅ Teacher skill setup complete in {TEACHER_DATA_DIR}")
    print("📁 Project mode folder:")
    print(f"   {TEACHER_DATA_DIR / 'projects'}")
    print(f"📖 Start a session by saying: 'teach mode' or 'project mode'")

def update_skill() -> None:
    """Updates the skill files using git pull."""
    print("🔄 Updating Teacher Skill...")
    try:
        subprocess.check_call(["git", "pull"], cwd=str(Path(__file__).resolve().parents[1]))
        print("✅ Teacher skill updated. Your data is untouched.")
    except Exception as e:
        print(f"❌ Failed to update: {e}")

def check_update() -> dict:
    """Checks for updates by reading local version vs remote."""
    local_skill_json = Path(__file__).resolve().parents[1] / "skill.json"
    if not local_skill_json.exists():
        return {"error": "skill.json not found"}
        
    try:
        with open(local_skill_json, 'r') as f:
            local_data = json.load(f)
            current_version = local_data.get("version", "0.0.0")
            
        # Mock fetching remote version for now
        return {
            "current": current_version,
            "latest": current_version, # Placeholder
            "update_available": False
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Teacher Skill Universal Installer")
    parser.add_argument("--agent", help="Target agent (gemini-cli, claude-code, copilot, cursor, universal, auto)", default="auto")
    parser.add_argument("--check", help="Check if the skill is installed", action="store_true")
    parser.add_argument("--update", help="Update the skill", action="store_true")
    parser.add_argument("--check-update", help="Check for skill updates", action="store_true")
    args = parser.parse_args()
    
    if args.check:
        if TEACHER_DATA_DIR.exists() and (TEACHER_DATA_DIR / "sessions").exists():
            print("installed")
        else:
            print("not_installed")
        sys.exit(0)
        
    if args.update:
        update_skill()
        sys.exit(0)
        
    if args.check_update:
        print(json.dumps(check_update()))
        sys.exit(0)
        
    install(args.agent)
