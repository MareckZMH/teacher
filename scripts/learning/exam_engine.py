import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import uuid
import logging
from datetime import datetime
from memory.memory import get_teacher_dir, _slug, _write, _read
from core.socratic_engine import evaluate_attempt

log = logging.getLogger(__name__)

EXAMS_DIR = get_teacher_dir() / "exams"

def create_exam(subject: str, scope: str = "unit",
                unit_number: int | None = None,
                time_limit: int | None = None) -> dict:
    """Builds an exam from subject concepts."""
    EXAMS_DIR.mkdir(parents=True, exist_ok=True)
    
    from learning.curriculum_builder import get_all_concepts_flat
    concepts = get_all_concepts_flat(subject)
    
    # Filter concepts by unit if applicable
    if scope == "unit" and unit_number is not None:
        # Simplified: in a real implementation we'd filter by unit metadata
        # For now, let's take a slice of concepts
        per_unit = 5
        start = (unit_number - 1) * per_unit
        concepts = concepts[start:start+per_unit]
    
    exam_id = str(uuid.uuid4())[:8]
    questions = []
    
    for i, concept in enumerate(concepts):
        questions.append({
            "id": f"q{i+1}",
            "concept": concept,
            "type": "recall" if i % 2 == 0 else "application",
            "question": f"Explain the core mechanics of {concept}.", # Placeholder
            "expected_keywords": [concept],
            "difficulty": 3,
            "answer": None,
            "score": None,
            "feedback": None
        })
    
    exam = {
        "id": exam_id,
        "subject": _slug(subject),
        "title": f"{subject} {scope.capitalize()} Exam",
        "scope": scope,
        "unit_number": unit_number,
        "created": datetime.now().isoformat(),
        "time_limit_minutes": time_limit,
        "started_at": None,
        "submitted_at": None,
        "questions": questions,
        "total_score": None,
        "passed": None,
        "pass_threshold": 0.65,
        "submission_source": None,
        "submission_path": None,
        "verdict": None
    }
    
    _save_exam(exam)
    return exam

def _save_exam(exam: dict):
    path = EXAMS_DIR / f"{exam['subject']}_exam_{exam['id']}.json"
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(exam, f, indent=2)

def start_exam(exam: dict) -> dict:
    """Sets started_at = now."""
    exam["started_at"] = datetime.now().isoformat()
    _save_exam(exam)
    
    limit_msg = f"{exam['time_limit_minutes']} minutes" if exam['time_limit_minutes'] else "No time limit"
    return {
        "message": f"Exam started. {len(exam['questions'])} questions. {limit_msg}.",
        "first_question": get_inline_question(exam, 0)
    }

def get_inline_question(exam: dict, index: int) -> str:
    """Returns formatted question string."""
    if index >= len(exam["questions"]):
        return "End of exam."
    q = exam["questions"][index]
    return f"Question {index+1} of {len(exam['questions'])} — {q['concept']} ({q['difficulty']}★)\n{q['question']}"

def submit_exam(exam: dict, answers: list[str], source: str = "inline", path: str | None = None) -> dict:
    """Scores exam answers."""
    exam["submitted_at"] = datetime.now().isoformat()
    exam["submission_source"] = source
    exam["submission_path"] = path
    
    total_score = 0
    for i, q in enumerate(exam["questions"]):
        if i < len(answers):
            q["answer"] = answers[i]
            # Call socratic_engine to evaluate
            eval_result = evaluate_attempt(q["concept"], q["answer"], q["difficulty"])
            q["score"] = eval_result["score"]
            q["feedback"] = eval_result["feedback"]
            total_score += q["score"]
        else:
            q["score"] = 0
            q["feedback"] = "No answer provided."
            
    avg_score = total_score / len(exam["questions"])
    exam["total_score"] = avg_score
    exam["passed"] = avg_score >= exam["pass_threshold"]
    
    exam["verdict"] = "PASSED" if exam["passed"] else "FAILED"
    _save_exam(exam)
    return exam

def generate_exam_report(exam: dict, personality: str = "adaptive") -> str:
    """Returns formatted Markdown report."""
    status = "✅ PASSED" if exam["passed"] else "❌ FAILED"
    report = [
        f"# 📋 Exam Report — {exam['title']}",
        f"**Subject:** {exam['subject']} | **Date:** {exam['submitted_at']} | **Score:** {exam['total_score']*100:.1f}%",
        f"**Result:** {status} (threshold: {exam['pass_threshold']*100:.0f}%)\n",
        "## Question Breakdown"
    ]
    
    for i, q in enumerate(exam["questions"]):
        mark = "✅" if q["score"] >= 0.7 else "❌"
        report.append(f"{mark} Q{i+1}: {q['concept']} — {q['score']*100:.0f}% — {q['feedback']}")
        
    report.append("\n## Strengths")
    strengths = [q["concept"] for q in exam["questions"] if q["score"] >= 0.7]
    report.append(", ".join(strengths) if strengths else "None")
    
    report.append("\n## Needs Work")
    weaknesses = [q["concept"] for q in exam["questions"] if q["score"] < 0.6]
    report.append(", ".join(weaknesses) if weaknesses else "None")
    
    report.append(f"\n## Verdict\n{_get_verdict_message(exam, personality)}")
    
    return "\n".join(report)

def _get_verdict_message(exam: dict, personality: str) -> str:
    score = exam["total_score"]
    passed = exam["passed"]
    
    if passed:
        if personality == "humorous":
            return "You passed. And not barely — you actually passed. I'm reluctantly impressed."
        if personality == "strict":
            return "Passed. Performance meets standard."
        return "Good momentum. You've demonstrated solid mastery of these concepts."
    else:
        if personality == "humorous":
            return "You did not pass. The good news: now you know exactly what to fix. The bad news: we're doing this again."
        if personality == "strict":
            return "Failed. Score below threshold. Study the weak concepts above and resubmit."
        return "Not quite there yet. Focus on the 'Needs Work' section and we'll try again."

def save_exam_report(exam: dict, subject: str) -> str:
    from reporting.session_report import SESSIONS_DIR
    path = SESSIONS_DIR / f"{subject}_exam_{exam['id']}.md"
    content = generate_exam_report(exam)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    return str(path)

def can_retake(exam: dict) -> bool:
    return exam["passed"] == False

def schedule_retake(exam: dict, days: int = 2) -> dict:
    new_exam = create_exam(exam["subject"], exam["scope"], exam["unit_number"], exam["time_limit_minutes"])
    new_exam["title"] += f" (Retake of {exam['id']})"
    _save_exam(new_exam)
    return new_exam
