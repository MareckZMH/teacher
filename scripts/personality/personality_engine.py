import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import logging
from datetime import datetime

log = logging.getLogger(__name__)

def get_personality(course: dict | None = None, profile: dict | None = None) -> str:
    """Returns active personality string."""
    if course and "teacher_personality" in course:
        return course["teacher_personality"]
    if profile:
        return profile.get("preferred_personality", "adaptive")
    return "adaptive"

def detect_learner_energy(session_events: list[dict]) -> str:
    """Analyzes early session events to detect learner's energy level."""
    if not session_events:
        return "normal"
    
    recent = session_events[:10]
    shortcut_attempts = sum(1 for e in recent if e.get("type") == "shortcut_attempt")
    if shortcut_attempts > 0:
        return "frustrated"
    
    correct_answers = [e for e in recent if e.get("type") == "answer" and e.get("score", 0) >= 0.7]
    if len(correct_answers) >= 3:
        return "high"
    
    answers = [e for e in recent if e.get("type") == "answer"]
    if answers:
        # Simplified: if answers are very short on average
        # This would require actual text content which may not be in events
        pass
        
    return "normal"

def adapt_personality(base_personality: str, energy: str) -> str:
    """Shifts personality based on learner energy if base is 'adaptive'."""
    if base_personality != "adaptive":
        return base_personality
        
    if energy == "high":
        return "strict" # Push harder
    if energy == "frustrated":
        return "humorous" # Lighten up
    return "adaptive"

def get_acknowledgment(correct: bool, streak: int, personality: str) -> str:
    """Returns the acknowledgment line after a correct answer."""
    if not correct:
        if personality == "humorous": return "Nope. But I like the confidence."
        if personality == "strict": return "Incorrect."
        return "Not quite. Let's look at why."

    if streak >= 5:
        if personality == "humorous": return "Okay at this point I need to make this harder or we're both wasting our time."
        if personality == "strict": return "Five consecutive correct answers. Escalating difficulty."
        return "Five straight. You've earned harder questions."
    
    if streak >= 3:
        if personality == "humorous": return "Three in a row. You're dangerous now."
        if personality == "strict": return "Consistent. Expected at this point."
        return "Strong streak. You're in a good rhythm."
        
    if personality == "humorous": return "There it is. Took a second but you got there."
    if personality == "strict": return "Correct."
    return "Good. Keep going."

def get_breakthrough_message(concept: str, personality: str) -> str:
    """Called when a concept jumps to mastered in one session."""
    if personality == "humorous":
        return f"Wait — did you just master {concept} in one session? I've seen people struggle with that for weeks. I'm simultaneously proud and suspicious."
    if personality == "strict":
        return f"{concept} mastered. Noted. Moving on."
    return f"That clicked fast. {concept} is solid now. This is what real progress looks like."

def get_session_opener(course_summary: str, personality: str, days_since_last: int) -> str:
    """Returns the opening line of every session."""
    prefix = ""
    if course_summary:
        prefix = course_summary + "\n\n"

    if days_since_last == 0:
        if personality == "humorous": msg = "Back already? Good. Let's not waste it."
        elif personality == "strict": msg = "Second session today. Efficiency noted."
        else: msg = "Two sessions in one day. Let's make this count."
    elif days_since_last == 1:
        if personality == "humorous": msg = "Back. Good. Let's pick up where we left off."
        elif personality == "strict": msg = "Session resumed. One day gap. Acceptable."
        else: msg = "Good to see you back. Ready to continue?"
    elif 2 <= days_since_last <= 4:
        if personality == "humorous": msg = f"{days_since_last} days. The material waited. Patiently. Unlike me."
        elif personality == "strict": msg = f"{days_since_last} day gap. Warmup is mandatory. Do not argue."
        else: msg = f"It's been {days_since_last} days. Quick warmup first, then we continue."
    else: # 5+ days
        if personality == "humorous": msg = f"{days_since_last} days. I was starting to think you'd quit. Glad you didn't. Let's see what survived."
        elif personality == "strict": msg = f"{days_since_last} day absence. Significant decay expected. Full warmup. No exceptions."
        else: msg = f"It's been {days_since_last} days — that's a long gap. We'll do a full warmup before anything new. No judgment, just making sure the foundation is solid."

    return prefix + msg
