#!/usr/bin/env python3
import json
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
pomodoro.py — Pomodoro timer integration for study sessions.
"""

def start_pomodoro(session: dict, work_minutes: int = 25) -> dict:
    session["pomodoro"] = {
        "enabled": True,
        "work_minutes": work_minutes,
        "break_minutes": 5,
        "long_break_minutes": 15,
        "pomodoros_completed": 0,
        "current_start": datetime.now().isoformat(),
        "state": "working"
    }
    return session

def check_pomodoro(session: dict) -> dict:
    pom = session.get("pomodoro")
    if not pom or not pom.get("enabled"):
        return {"enabled": False}
        
    start = datetime.fromisoformat(pom["current_start"])
    now = datetime.now()
    elapsed = (now - start).total_seconds() / 60
    
    state = pom["state"]
    duration = pom["work_minutes"] if state == "working" else pom["break_minutes"] if state == "break" else pom["long_break_minutes"]
    
    remaining = max(0, duration - elapsed)
    action_needed = remaining <= 0
    
    message = ""
    if action_needed:
        if state == "working":
            message = "Timer done. Take your break. Close the screen for 5 minutes."
        else:
            message = "Break done. Back to it."
            
    return {
        "enabled": True,
        "state": state,
        "minutes_elapsed": int(elapsed),
        "minutes_remaining": int(remaining),
        "action_needed": action_needed,
        "message": message
    }

def complete_pomodoro(session: dict) -> dict:
    pom = session.get("pomodoro")
    if not pom: return session
    
    if pom["state"] == "working":
        pom["pomodoros_completed"] += 1
        if pom["pomodoros_completed"] % 4 == 0:
            pom["state"] = "long_break"
        else:
            pom["state"] = "break"
    else:
        pom["state"] = "working"
        
    pom["current_start"] = datetime.now().isoformat()
    return session

def get_pomodoro_summary(session: dict) -> str:
    pom = session.get("pomodoro")
    if not pom: return ""
    total_time = pom["pomodoros_completed"] * pom["work_minutes"]
    return f"🍅 {pom['pomodoros_completed']} pomodoros completed today. Total focus time: {total_time} minutes."

if __name__ == "__main__":
    # Test/CLI usage
    pass
