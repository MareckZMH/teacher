import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import uuid
import logging
from datetime import datetime
from memory.memory import get_teacher_dir, _slug, _write, _read

log = logging.getLogger(__name__)

SUBMISSIONS_DIR = get_teacher_dir() / "submissions"
LOG_FILE = SUBMISSIONS_DIR / "log.json"
AGENT_SUBMISSIONS_DIR = Path.home() / ".agent" / "teacher" / "submissions"
LOCAL_SUBMISSIONS_DIR = Path("./.teacher/submissions")

def get_watch_dirs() -> list[Path]:
    """Returns list of all submission watch directories that exist."""
    dirs = [SUBMISSIONS_DIR, AGENT_SUBMISSIONS_DIR, LOCAL_SUBMISSIONS_DIR]
    return [d for d in dirs if d.exists()]

def scan_for_submissions(subject: str | None = None) -> list[Path]:
    """Scans all watch directories for unprocessed submission files. Returns paths."""
    watch_dirs = get_watch_dirs()
    found_files = []
    supported_exts = {'.md', '.txt', '.py', '.js', '.ts', '.json', '.pdf', '.rst'}
    
    log_data = load_submission_log()
    processed_files = {s["file_path"] for s in log_data["submissions"] if s["file_path"]}
    
    for d in watch_dirs:
        for f in d.iterdir():
            if f.is_file() and f.suffix in supported_exts:
                if str(f) not in processed_files and ".processed" not in f.name:
                    if not subject or _slug(subject) in f.name.lower():
                        found_files.append(f)
    return found_files

def analyze_submission(content: str, file_name: str, extension: str) -> dict:
    """Heuristic analysis of content string."""
    words = content.split()
    word_count = len(words)
    has_code = "```" in content or any(line.startswith("    ") for line in content.splitlines())
    
    return {
        "word_count": word_count,
        "has_code": has_code,
        "line_count": len(content.splitlines()),
        "file_name": file_name,
        "extension": extension
    }

def load_submission_log() -> dict:
    """Reads ~/.gemini/teacher/submissions/log.json"""
    if not LOG_FILE.exists():
        return {"submissions": []}
    try:
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {"submissions": []}

def save_submission_log(data: dict) -> None:
    """Writes to ~/.gemini/teacher/submissions/log.json"""
    SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def accept_submission(content: str, source: str, subject: str, 
                      assignment_id: str | None = None, 
                      file_path: Path | None = None) -> dict:
    """Creates a submission record and saves to log."""
    log_data = load_submission_log()
    
    analysis = analyze_submission(content, file_path.name if file_path else "pasted", file_path.suffix if file_path else ".txt")
    
    submission = {
        "id": str(uuid.uuid4())[:8],
        "assignment_id": assignment_id,
        "subject": _slug(subject),
        "type": "homework" if assignment_id else "freeform",
        "source": source,
        "file_path": str(file_path) if file_path else None,
        "content": content,
        "submitted_at": datetime.now().isoformat(),
        "processed": False,
        "score": None,
        "feedback": None,
        "word_count": analysis["word_count"],
        "has_code": analysis["has_code"]
    }
    
    log_data["submissions"].append(submission)
    save_submission_log(log_data)
    return submission

def infer_assignment(content: str, subject: str, pending_assignments: list[dict]) -> dict | None:
    """Tries to match content to a pending assignment."""
    content_lower = content.lower()
    for assignment in pending_assignments:
        concept = assignment.get("concept", "").lower()
        title = assignment.get("title", "").lower()
        if concept in content_lower or any(word in content_lower for word in title.split()):
            return assignment
    return pending_assignments[0] if pending_assignments else None

def process_submission(submission: dict, assignment: dict | None) -> dict:
    """Scores submission and updates log."""
    from learning.homework_engine import verify_homework
    
    if assignment:
        # Use existing logic from homework_engine
        result = verify_homework(assignment, submission["content"])
        submission["score"] = result["score"]
        submission["feedback"] = result["feedback"]
        submission["assignment_id"] = assignment["id"]
    else:
        # Generic rubric
        if submission["word_count"] >= 150 and submission["has_code"]:
            score = 0.8
            feedback = "Comprehensive submission with code examples. Good depth."
        elif submission["word_count"] >= 100:
            score = 0.6
            feedback = "Solid effort, but could use more specific examples."
        elif submission["word_count"] >= 50:
            score = 0.4
            feedback = "A bit brief. Try to expand your explanations next time."
        else:
            score = 0.2
            feedback = "Too short to demonstrate mastery. Please go into more detail."
        
        submission["score"] = score
        submission["feedback"] = feedback
    
    submission["processed"] = True
    
    # Update log
    log_data = load_submission_log()
    for i, s in enumerate(log_data["submissions"]):
        if s["id"] == submission["id"]:
            log_data["submissions"][i] = submission
            break
    save_submission_log(log_data)
    
    return submission

def get_unprocessed(subject: str | None = None) -> list[dict]:
    log_data = load_submission_log()
    submissions = [s for s in log_data["submissions"] if not s["processed"]]
    if subject:
        slug = _slug(subject)
        submissions = [s for s in submissions if s["subject"] == slug]
    return submissions

def get_submission_summary(subject: str) -> dict:
    log_data = load_submission_log()
    slug = _slug(subject)
    subj_submissions = [s for s in log_data["submissions"] if s["subject"] == slug]
    
    processed = [s for s in subj_submissions if s["processed"]]
    scores = [s["score"] for s in processed if s["score"] is not None]
    
    return {
        "total": len(subj_submissions),
        "processed": len(processed),
        "pending": len(subj_submissions) - len(processed),
        "average_score": sum(scores) / len(scores) if scores else 0.0,
        "by_type": {
            "homework": sum(1 for s in subj_submissions if s["type"] == "homework"),
            "exam": sum(1 for s in subj_submissions if s["type"] == "exam"),
            "freeform": sum(1 for s in subj_submissions if s["type"] == "freeform")
        },
        "by_source": {
            "file": sum(1 for s in subj_submissions if s["source"] == "file"),
            "paste": sum(1 for s in subj_submissions if s["source"] == "paste")
        }
    }
