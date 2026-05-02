import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
from datetime import datetime
from memory.memory import get_teacher_dir
from memory.session_manager import list_sessions, close_session
from memory.parenthesis import get_state, close_parenthesis

def recover_sessions():
    """Finds unclosed sessions and closes them. Returns number recovered."""
    recovered = 0
    # Logic: Search sessions directory for files where closed_at is null
    session_dir = get_teacher_dir() / "sessions"
    if not session_dir.exists():
        return 0
    
    for session_file in session_dir.glob("*.json"):
        try:
            with open(session_file, 'r') as f:
                data = json.load(f)
            if data.get("closed_at") is None:
                close_session(data, summary="Session recovered after crash/timeout.")
                recovered += 1
        except Exception:
            continue
    return recovered

def recover_parenthesis():
    """Clears active parenthesis if it's stale (e.g. older than 2 hours)."""
    state = get_state()
    if state.get("active"):
        # For simplicity, we just clear it if this script is run
        # as it's run at the start of a new interaction.
        close_parenthesis()
        return True
    return False

if __name__ == "__main__":
    recovered_count = recover_sessions()
    if recovered_count > 0:
        print(f"recovered_session:{recovered_count}")
    
    if recover_parenthesis():
        print("recovered_parenthesis")
