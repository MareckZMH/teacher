#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path
import sys
import uuid

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from users.user_manager import get_user_data_dir

"""
mistake_patterns.py — Tracks recurring mistakes and surfaces them explicitly.
"""

def record_mistake(subject: str, concept: str, user_answer: str, keywords_missing: list[str]) -> dict:
    user_dir = get_user_data_dir()
    mistake_file = user_dir / "mistake_patterns.json"
    
    if mistake_file.exists():
        data = json.loads(mistake_file.read_text(encoding="utf-8"))
    else:
        data = {"patterns": []}
    
    # Classify mistake
    mistake_type = "confusion"
    if not user_answer or len(user_answer.split()) < 5:
        mistake_type = "gap"
    elif any(kw in user_answer.lower() for kw in ["don't know", "idk", "not sure"]):
        mistake_type = "gap"
    elif keywords_missing and len(keywords_missing) > 2:
        mistake_type = "misconception"
    else:
        mistake_type = "careless"

    # Find existing pattern
    pattern = next((p for p in data["patterns"] if p["subject"] == subject and p["concept"] == concept and p["mistake_type"] == mistake_type and not p["resolved"]), None)
    
    if pattern:
        pattern["occurrences"] += 1
        pattern["last_seen"] = datetime.now().isoformat()
        pattern["description"] = f"Missing keywords: {', '.join(keywords_missing)}"
    else:
        pattern = {
            "id": str(uuid.uuid4()),
            "subject": subject,
            "concept": concept,
            "mistake_type": mistake_type,
            "description": f"Missing keywords: {', '.join(keywords_missing)}",
            "occurrences": 1,
            "first_seen": datetime.now().isoformat(),
            "last_seen": datetime.now().isoformat(),
            "resolved": False,
            "related_concepts": []
        }
        data["patterns"].append(pattern)
        
    mistake_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return pattern

def get_active_patterns(subject: str | None = None) -> list[dict]:
    user_dir = get_user_data_dir()
    mistake_file = user_dir / "mistake_patterns.json"
    if not mistake_file.exists(): return []
    
    data = json.loads(mistake_file.read_text(encoding="utf-8"))
    patterns = [p for p in data["patterns"] if not p["resolved"]]
    if subject:
        patterns = [p for p in patterns if p["subject"] == subject]
    return sorted(patterns, key=lambda x: x["occurrences"], reverse=True)

def get_pattern_summary(subject: str) -> str:
    patterns = get_active_patterns(subject)
    if not patterns: return f"No recurring mistakes found in {subject} yet."
    
    lines = [f"⚠️ Recurring mistakes in {subject}:"]
    for i, p in enumerate(patterns[:3], 1):
        lines.append(f"{i}. {p['concept']} — {p['mistake_type']} ({p['occurrences']} times)")
    return "\n".join(lines)

def auto_resolve(subject: str) -> int:
    user_dir = get_user_data_dir()
    subject_file = user_dir / "subjects" / f"{subject.lower().replace(' ', '-')}.json"
    if not subject_file.exists(): return 0
    
    subj_data = json.loads(subject_file.read_text(encoding="utf-8"))
    concepts = subj_data.get("concepts", {})
    
    mistake_file = user_dir / "mistake_patterns.json"
    if not mistake_file.exists(): return 0
    data = json.loads(mistake_file.read_text(encoding="utf-8"))
    
    resolved_count = 0
    for p in data["patterns"]:
        if p["subject"] == subject and not p["resolved"]:
            concept_data = concepts.get(p["concept"], {})
            if concept_data.get("status") == "mastered":
                p["resolved"] = True
                resolved_count += 1
                
    if resolved_count > 0:
        mistake_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return resolved_count

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(get_pattern_summary(sys.argv[1]))
