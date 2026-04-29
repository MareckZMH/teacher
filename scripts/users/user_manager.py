#!/usr/bin/env python3
import os
import json
import shutil
from pathlib import Path

"""
user_manager.py — Multi-user support for the teacher skill.
Manages user profiles and isolated data directories.
"""

BASE_DATA_DIR = Path.home() / ".gemini" / "teacher"
USERS_DIR = BASE_DATA_DIR / "users"
ACTIVE_USER_FILE = BASE_DATA_DIR / "active_user.txt"

def get_active_user() -> str:
    """Reads active_user.txt. Returns 'default' if not found."""
    if not ACTIVE_USER_FILE.exists():
        create_user("default")
        return "default"
    return ACTIVE_USER_FILE.read_text(encoding="utf-8").strip()

def get_user_data_dir(username: str | None = None) -> Path:
    """Returns Path to user's data directory."""
    if username is None:
        username = get_active_user()
    user_dir = USERS_DIR / username
    if not user_dir.exists():
        create_user(username)
    return user_dir

def list_users() -> list[str]:
    """Returns list of usernames from users/ directory."""
    if not USERS_DIR.exists():
        return []
    return [d.name for d in USERS_DIR.iterdir() if d.is_dir()]

def create_user(username: str) -> dict:
    """Creates user directory structure and default profile."""
    user_dir = USERS_DIR / username
    for sub in ["subjects", "sessions", "courses", "submissions", "exams"]:
        (user_dir / sub).mkdir(parents=True, exist_ok=True)
    
    profile_path = user_dir / "profile.json"
    if not profile_path.exists():
        default_profile = {
            "name": username,
            "preferred_language": "en",
            "learning_style": "",
            "pace": "normal",
            "first_session": None,
            "total_sessions": 0,
            "subjects_studied": [],
            "voice_mode": False
        }
        profile_path.write_text(json.dumps(default_profile, indent=2), encoding="utf-8")
    
    if not ACTIVE_USER_FILE.exists():
        switch_user(username)
        
    return json.loads(profile_path.read_text(encoding="utf-8"))

def switch_user(username: str) -> dict:
    """Saves current active user and returns their profile."""
    ACTIVE_USER_FILE.parent.mkdir(parents=True, exist_ok=True)
    ACTIVE_USER_FILE.write_text(username, encoding="utf-8")
    return create_user(username)

def migrate_to_multiuser() -> None:
    """Moves existing data from ~/.gemini/teacher/ root into users/default/."""
    default_dir = USERS_DIR / "default"
    if default_dir.exists() and any(default_dir.iterdir()):
        # Already migrated or new setup
        return

    default_dir.mkdir(parents=True, exist_ok=True)
    
    # Files/folders to move
    to_move = [
        "profile.json", "subjects", "sessions", "courses", 
        "submissions", "exams", "homework"
    ]
    
    for item in to_move:
        src = BASE_DATA_DIR / item
        dst = default_dir / item
        if src.exists():
            if src.is_dir():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.move(str(src), str(dst))
            else:
                shutil.move(str(src), str(dst))

    switch_user("default")

if __name__ == "__main__":
    import sys
    if "--active" in sys.argv:
        if not ACTIVE_USER_FILE.exists():
            print("none")
        else:
            print(get_active_user())
    elif "--list" in sys.argv:
        print("\n".join(list_users()))
    elif "--migrate" in sys.argv:
        migrate_to_multiuser()
        print("Migrated to multi-user.")
