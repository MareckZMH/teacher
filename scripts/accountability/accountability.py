#!/usr/bin/env python3
import json
from datetime import datetime, date
from pathlib import Path
import sys

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from users.user_manager import get_user_data_dir

"""
accountability.py — Manages streaks, absences, and study reminders.
"""

def load_accountability() -> dict:
    user_dir = get_user_data_dir()
    acc_file = user_dir / "accountability.json"
    default = {
        "current_streak": 0,
        "longest_streak": 0,
        "last_session_date": None,
        "total_sessions": 0,
        "absences": [],
        "commitments": [],
        "reminder_file": str(user_dir / "reminders" / "today.md")
    }
    if not acc_file.exists():
        return default
    try:
        return {**default, **json.loads(acc_file.read_text(encoding="utf-8"))}
    except:
        return default

def save_accountability(data: dict) -> None:
    user_dir = get_user_data_dir()
    acc_file = user_dir / "accountability.json"
    acc_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

def update_streak() -> dict:
    data = load_accountability()
    today = date.today().isoformat()
    last_date = data["last_session_date"]
    
    if last_date:
        last = date.fromisoformat(last_date)
        delta = (date.today() - last).days
        
        if delta == 1:
            data["current_streak"] += 1
        elif delta > 1:
            absence = {
                "from": (last + timedelta(days=1)).isoformat(),
                "to": (date.today() - timedelta(days=1)).isoformat(),
                "days": delta - 1,
                "subject": None,
                "acknowledged": False
            }
            data["absences"].append(absence)
            data["current_streak"] = 1
        elif delta == 0:
            pass # Same day, no streak change
    else:
        data["current_streak"] = 1
        
    if data["current_streak"] > data["longest_streak"]:
        data["longest_streak"] = data["current_streak"]
        
    data["last_session_date"] = today
    data["total_sessions"] += 1
    save_accountability(data)
    return data

def check_absence() -> dict | None:
    data = load_accountability()
    unacknowledged = [a for a in data["absences"] if not a.get("acknowledged")]
    return unacknowledged[-1] if unacknowledged else None

def acknowledge_absence(absence_index: int = -1) -> None:
    data = load_accountability()
    if data["absences"]:
        data["absences"][absence_index]["acknowledged"] = True
        save_accountability(data)

def get_absence_message(absence: dict, personality: str = "adaptive") -> str:
    days = absence["days"]
    if days <= 3:
        if personality == "humorous": return f"You were gone {days} days. I didn't worry. Much."
        if personality == "strict": return f"{days} day gap noted."
        return f"Welcome back. {days} days since your last session."
    elif days <= 7:
        if personality == "humorous": return f"{days} days. The concepts you learned are already decaying. Shall we check the damage?"
        if personality == "strict": return f"{days} day absence. Warmup is mandatory. Expect score regression."
        return f"It's been {days} days. Some concepts will have decayed. Let's warmup first."
    else:
        if personality == "humorous": return f"{days} days. I'm not angry. I'm just... recalibrating my expectations. What happened?"
        if personality == "strict": return f"{days} day absence. This is unacceptable. We are doing a full review before any new material."
        return f"You've been away {days} days. That's a significant gap. Let's review before continuing."

def get_streak_message(streak: int, personality: str = "adaptive") -> str:
    if streak == 3:
        if personality == "humorous": return "Three sessions straight. You're building a habit. Don't break it."
        if personality == "strict": return "Three consecutive sessions. Maintain."
        return "Three in a row. That consistency matters."
    elif streak == 7:
        if personality == "humorous": return "A full week. I'm genuinely impressed. Don't make me regret saying that."
        if personality == "strict": return "Seven consecutive sessions. Above average consistency."
        return "One week straight. This is how mastery happens."
    elif streak >= 14:
        if personality == "humorous": return f"{streak} days straight. At this point I think you might actually finish this."
        if personality == "strict": return f"{streak} sessions. Exemplary consistency."
        return f"{streak} days of consistent study. Your retention will reflect this."
    return ""

def write_reminder_file() -> str:
    data = load_accountability()
    user_dir = get_user_data_dir()
    reminder_dir = user_dir / "reminders"
    reminder_dir.mkdir(parents=True, exist_ok=True)
    
    reminder_path = reminder_dir / "today.md"
    
    last_date = data["last_session_date"]
    days_ago = (date.today() - date.fromisoformat(last_date)).days if last_date else "?"
    
    content = f"""# Study Reminder — {date.today().isoformat()}

Last session: {days_ago} days ago
Streak: {data['current_streak']} days

> Open Gemini CLI and say "continue my lesson"
"""
    reminder_path.write_text(content, encoding="utf-8")
    return str(reminder_path)

if __name__ == "__main__":
    import sys
    if "--update" in sys.argv:
        res = update_streak()
        abs_ = check_absence()
        if abs_:
            print(f"ABSENCE:{json.dumps(abs_)}")
        elif res["current_streak"] >= 3:
            print(f"STREAK:{res['current_streak']}")
    elif "--remind" in sys.argv:
        print(write_reminder_file())
