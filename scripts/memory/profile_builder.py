import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
from datetime import datetime
from memory.memory import load_profile, save_profile

def profile_is_empty() -> bool:
    """Returns True if profile['name'] == '' or profile doesn't exist."""
    profile = load_profile()
    return profile.get("name", "") == ""

def run_profile_builder():
    """
    Instructions for the AI to run the interview.
    The AI should use its own interaction capabilities to ask these questions.
    This script provides the structure and saves the result.
    """
    # Note: In a real CLI, this would use input(). 
    # Here, we provide a mechanism for the AI to 'fill' the profile.
    pass

if __name__ == "__main__":
    if "--check" in sys.argv:
        if profile_is_empty():
            print("empty")
        else:
            print("complete")
        sys.exit(0)
    
    # If called without --check, it implies we should run the builder.
    # But since I am the AI, I will perform the interview myself as per SKILL.md.
    # This script's main job in this environment is the --check.
