import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import uuid
import logging
from datetime import datetime, timedelta
from memory.memory import get_teacher_dir, _slug, _write, _read

log = logging.getLogger(__name__)

HOMEWORK_DIR = get_teacher_dir() / "homework"

def ensure_homework_dir():
    HOMEWORK_DIR.mkdir(parents=True, exist_ok=True)

def generate_homework(subject: str, concept: str, task_description: str) -> dict:
    """Implement the homework schema and generate a new homework task."""
    ensure_homework_dir()
    homework_id = str(uuid.uuid4())[:8]
    
    homework_data = {
        "homework_id": homework_id,
        "subject": _slug(subject),
        "concept": concept,
        "task": task_description,
        "due_date": (datetime.now() + timedelta(days=2)).isoformat(),
        "status": "pending",
        "submission": None,
        "grade": 0.0,
        "created_at": datetime.now().isoformat()
    }
    save_homework(homework_data)
    return homework_data

def save_homework(homework_data: dict) -> None:
    """Saves homework data to ~/.gemini/teacher/homework/<id>.json."""
    ensure_homework_dir()
    homework_id = homework_data["homework_id"]
    path = HOMEWORK_DIR / f"{homework_id}.json"
    _write(path, homework_data)

def verify_homework(homework_id: str, submission: str, expected_keywords: list) -> dict:
    """Verifies homework based on length, keywords, and effort."""
    path = HOMEWORK_DIR / f"{homework_id}.json"
    if not path.exists():
        return {"status": "error", "message": "Homework not found."}
        
    homework = _read(path, {})
    
    # Heuristics
    # 1. Length check
    words = submission.split()
    length_score = min(1.0, len(words) / 50.0) # 50 words for full length score
    
    # 2. Keyword check
    found_keywords = [kw for kw in expected_keywords if kw.lower() in submission.lower()]
    keyword_score = len(found_keywords) / len(expected_keywords) if expected_keywords else 1.0
    
    # 3. Effort check (code/examples/explanation)
    effort_score = 0.0
    if "```" in submission: # Contains code
        effort_score += 0.4
    if any(ex in submission.lower() for ex in ["example", "instance", "like when", "imagine"]):
        effort_score += 0.3
    if len(submission) > 200: # Decent explanation length
        effort_score += 0.3
        
    final_grade = (length_score * 0.2) + (keyword_score * 0.5) + (effort_score * 0.3)
    final_grade = round(final_grade, 2)
    
    homework["status"] = "completed" if final_grade >= 0.6 else "pending"
    homework["submission"] = submission
    homework["grade"] = final_grade
    homework["updated_at"] = datetime.now().isoformat()
    
    save_homework(homework)
    
    return {
        "grade": final_grade,
        "passed": final_grade >= 0.6,
        "feedback": homework_check_message(final_grade, found_keywords, expected_keywords)
    }

def get_pending_homework(subject: str = None) -> list[dict]:
    """Returns all pending homework tasks, optionally filtered by subject."""
    ensure_homework_dir()
    all_hw = [_read(p, {}) for p in HOMEWORK_DIR.glob("*.json")]
    pending = [h for h in all_hw if h.get("status") == "pending"]
    if subject:
        subject_slug = _slug(subject)
        pending = [h for h in pending if h.get("subject") == subject_slug]
    return pending

def homework_check_message(grade: float, found_keywords: list, expected_keywords: list) -> str:
    """Generates a message based on the homework grade and keyword coverage."""
    if grade >= 0.9:
        return "Excellent work! You've covered all the bases and showed great effort."
    elif grade >= 0.7:
        return "Good job. You understood the core concepts. Maybe add more examples next time."
    elif grade >= 0.6:
        return "Passed, but it was a bit thin. You might want to review the missing pieces."
    else:
        missing = [kw for kw in expected_keywords if kw not in found_keywords]
        msg = f"This needs more work. You missed some key points: {', '.join(missing[:3])}."
        if len(missing) > 3:
            msg += " ...and others."
        return msg
