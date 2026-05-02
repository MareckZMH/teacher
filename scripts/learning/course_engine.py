import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import uuid
import logging
from datetime import datetime
from memory.memory import get_teacher_dir, load_profile, save_profile, _slug, _write, _read

log = logging.getLogger(__name__)

COURSES_DIR = get_teacher_dir() / "courses"

def ensure_courses_dir():
    COURSES_DIR.mkdir(parents=True, exist_ok=True)

def create_course(subject: str, title: str, description: str, units: list) -> dict:
    """Implement the course schema and create a new course."""
    ensure_courses_dir()
    slug = _slug(title)
    course_id = str(uuid.uuid4())[:8]
    
    course_data = {
        "course_id": course_id,
        "slug": slug,
        "subject": _slug(subject),
        "title": title,
        "description": description,
        "units": units, # list of dicts: {"title": str, "concepts": [str], "completed": bool}
        "sessions_completed": [],
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "status": "active",
        "pace": 1.0
    }
    save_course(course_data)
    return course_data

def save_course(course_data: dict) -> None:
    """Saves course data to ~/.gemini/teacher/courses/<slug>.json."""
    ensure_courses_dir()
    slug = course_data["slug"]
    path = COURSES_DIR / f"{slug}.json"
    _write(path, course_data)

def load_course(slug: str) -> dict | None:
    """Loads a course by its slug."""
    path = COURSES_DIR / f"{slug}.json"
    if not path.exists():
        return None
    return _read(path, {})

def list_courses() -> list[dict]:
    """Lists all available courses."""
    ensure_courses_dir()
    return [_read(p, {}) for p in COURSES_DIR.glob("*.json")]

def commit_to_course(course_id: str, subject: str) -> None:
    """Sets a course as active in the learner's profile."""
    profile = load_profile()
    profile["active_course_id"] = course_id
    profile["active_subject"] = subject
    if subject not in profile.get("subjects_studied", []):
        if "subjects_studied" not in profile:
            profile["subjects_studied"] = []
        profile["subjects_studied"].append(subject)
    save_profile(profile)

def get_active_course() -> dict | None:
    """Finds and returns the currently active course data."""
    profile = load_profile()
    active_id = profile.get("active_course_id")
    if not active_id:
        return None
    
    for course in list_courses():
        if course.get("course_id") == active_id:
            return course
    return None

def get_current_session_plan(course_id: str) -> dict | None:
    """Returns the plan for the next/current session of the course."""
    course = None
    for c in list_courses():
        if c.get("course_id") == course_id:
            course = c
            break
    
    if not course:
        return None
    
    # Find first incomplete unit
    current_unit = None
    for unit in course.get("units", []):
        if not unit.get("completed", False):
            current_unit = unit
            break
            
    if not current_unit:
        return None
        
    return {
        "course_title": course["title"],
        "unit_title": current_unit["title"],
        "concepts": current_unit["concepts"],
        "suggested_focus": current_unit["concepts"][0] if current_unit["concepts"] else None
    }

def mark_session_complete(course_id: str, session_id: str) -> None:
    """Marks a session as complete and updates course progress."""
    course = None
    slug = None
    for c in list_courses():
        if c.get("course_id") == course_id:
            course = c
            slug = c["slug"]
            break
    
    if not course:
        return
        
    if session_id not in course["sessions_completed"]:
        course["sessions_completed"].append(session_id)
        course["updated_at"] = datetime.now().isoformat()
        
        # Check if current unit is done (simplified logic: if session is complete, we might progress)
        # In a real scenario, we'd check if all concepts in the unit are mastered.
        # For now, let's just update the course data.
        save_course(course)

def calculate_pace(course_id: str) -> float:
    """Calculates the learning pace (sessions per week or similar)."""
    course = None
    for c in list_courses():
        if c.get("course_id") == course_id:
            course = c
            break
            
    if not course or not course.get("sessions_completed"):
        return 1.0
        
    created_at = datetime.fromisoformat(course["created_at"])
    days_passed = (datetime.now() - created_at).days or 1
    sessions_count = len(course["sessions_completed"])
    
    # sessions per day normalized
    pace = sessions_count / days_passed
    return round(pace, 2)

def get_pace_message(pace_score: float) -> str:
    """Returns a friendly message about the learner's pace."""
    if pace_score > 1.5:
        return "You're moving at a lightning pace! Keep the momentum."
    elif pace_score > 0.8:
        return "Steady progress. You're consistent and it's paying off."
    else:
        return "A bit slow lately. Try to squeeze in a short session today."

def update_learner_profile(course_id: str) -> None:
    """Updates the global learner profile based on course progress."""
    course = None
    for c in list_courses():
        if c.get("course_id") == course_id:
            course = c
            break
    if not course:
        return
        
    profile = load_profile()
    profile["total_sessions"] = profile.get("total_sessions", 0) + 1
    # Update pace in profile
    profile["pace_score"] = calculate_pace(course_id)
    save_profile(profile)

def should_push_harder(course_id: str) -> bool:
    """Determines if the learner should be challenged more."""
    course = None
    for c in list_courses():
        if c.get("course_id") == course_id:
            course = c
            break
    if not course:
        return False
        
    # Logic: if pace is high and sessions are successful (not tracked here perfectly)
    return calculate_pace(course_id) > 1.2

def should_ease_up(course_id: str) -> bool:
    """Determines if the learner is struggling and needs a break."""
    # Simplified logic
    return False

def get_push_message() -> str:
    return "You're handling this well. Let's raise the stakes a bit."

def get_ease_message() -> str:
    return "It's okay to slow down. Let's review the foundations."

def get_course_progress_summary(course_id: str) -> dict:
    """Returns a summary of course progress."""
    course = None
    for c in list_courses():
        if c.get("course_id") == course_id:
            course = c
            break
    if not course:
        return {}
        
    total_units = len(course["units"])
    completed_units = sum(1 for u in course["units"] if u.get("completed", False))
    
    return {
        "title": course["title"],
        "percent_complete": round((completed_units / total_units * 100), 1) if total_units else 0,
        "sessions_count": len(course["sessions_completed"]),
        "pace": calculate_pace(course_id),
        "status": course["status"]
    }
