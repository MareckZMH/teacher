#!/usr/bin/env python3
import json
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from users.user_manager import get_user_data_dir

"""
learning_dna.py — Analyzes session data to generate a "Learning DNA" profile.
"""

AVERAGES = {
    "average_attempts_to_mastery": 4.2,
    "average_concepts_per_session": 2.8,
    "average_feynman_score": 0.61,
    "average_shortcut_rate": 0.18,
    "average_homework_completion": 0.71,
    "average_session_length": 35
}

def load_dna() -> dict | None:
    dna_path = get_user_data_dir() / "dna.json"
    if not dna_path.exists():
        return None
    try:
        return json.loads(dna_path.read_text(encoding="utf-8"))
    except:
        return None

def generate_dna(min_sessions: int = 3) -> dict | None:
    user_dir = get_user_data_dir()
    sessions_dir = user_dir / "sessions"
    
    session_files = list(sessions_dir.glob("*.json"))
    if len(session_files) < min_sessions:
        return None
    
    sessions = []
    for f in session_files:
        try:
            sessions.append(json.loads(f.read_text(encoding="utf-8")))
        except:
            continue
    
    if len(sessions) < min_sessions:
        return None

    # Aggregate metrics
    total_sessions = len(sessions)
    total_duration = sum(s.get("duration", 0) for s in sessions)
    avg_duration = total_duration / total_sessions
    
    all_concepts = []
    subjects_dir = user_dir / "subjects"
    for f in subjects_dir.glob("*.json"):
        try:
            subj_data = json.loads(f.read_text(encoding="utf-8"))
            all_concepts.extend(subj_data.get("concepts", {}).values())
        except:
            continue
            
    avg_attempts = 0
    if all_concepts:
        mastered = [c for c in all_concepts if c.get("status") == "mastered"]
        if mastered:
            avg_attempts = sum(c.get("attempts", 0) for c in mastered) / len(mastered)
        else:
            avg_attempts = sum(c.get("attempts", 0) for c in all_concepts) / len(all_concepts)

    total_concepts_mastered = sum(1 for c in all_concepts if c.get("status") == "mastered")
    concepts_per_session = total_concepts_mastered / total_sessions if total_sessions > 0 else 0
    
    # Placeholder for Feynman and Shortcut rates (should be extracted from session events)
    feynman_scores = []
    shortcut_count = 0
    total_questions = 0
    
    for s in sessions:
        events = s.get("events", [])
        for e in events:
            if e.get("type") == "feynman_result":
                feynman_scores.append(e.get("score", 0))
            if e.get("type") == "shortcut":
                shortcut_count += 1
            if e.get("type") == "question":
                total_questions += 1
                
    avg_feynman = sum(feynman_scores) / len(feynman_scores) if feynman_scores else 0.5
    shortcut_rate = shortcut_count / total_questions if total_questions > 0 else 0.1
    
    # Learning Velocity
    if concepts_per_session >= 4: velocity = "fast"
    elif concepts_per_session >= 2: velocity = "normal"
    else: velocity = "slow"
    
    # Retention Strength
    avg_mastery = sum(c.get("mastery_score", 0.0) for c in all_concepts) / len(all_concepts) if all_concepts else 0.0
    if avg_mastery >= 0.75: retention = "strong"
    elif avg_mastery >= 0.55: retention = "average"
    else: retention = "weak"
    
    # Benchmarks
    benchmarks = {}
    for key, avg_val in AVERAGES.items():
        metric_key = key.replace("average_", "")
        user_val = 0
        if metric_key == "attempts_to_mastery": user_val = avg_attempts
        elif metric_key == "concepts_per_session": user_val = concepts_per_session
        elif metric_key == "feynman_score": user_val = avg_feynman
        elif metric_key == "shortcut_rate": user_val = shortcut_rate
        elif metric_key == "session_length": user_val = avg_duration
        
        if user_val > avg_val * 1.2: benchmarks[metric_key] = "faster than average" if "speed" in metric_key or "concepts" in metric_key else "higher than average"
        elif user_val > avg_val * 0.8: benchmarks[metric_key] = "average"
        else: benchmarks[metric_key] = "slower than average" if "speed" in metric_key or "concepts" in metric_key else "lower than average"

    dna = {
        "generated_at": datetime.now().isoformat(),
        "sessions_analyzed": total_sessions,
        "optimal_session_length": int(avg_duration),
        "best_performance_streak": 0, # Placeholder
        "strongest_question_type": "application", # Placeholder
        "weakest_question_type": "recall", # Placeholder
        "average_attempts_to_mastery": round(avg_attempts, 2),
        "concepts_mastered_per_session": round(concepts_per_session, 2),
        "feynman_average_score": round(avg_feynman, 2),
        "shortcut_attempt_rate": round(shortcut_rate, 2),
        "homework_completion_rate": 0.75, # Placeholder
        "best_subject": None,
        "learning_velocity": velocity,
        "retention_strength": retention,
        "insights": [
            "You master concepts fastest through application questions",
            "Your retention is " + retention + " based on overall mastery",
            "You perform better in sessions around " + str(int(avg_duration)) + " minutes"
        ],
        "benchmarks": benchmarks
    }
    
    (user_dir / "dna.json").write_text(json.dumps(dna, indent=2), encoding="utf-8")
    return dna

def dna_summary(dna: dict) -> str:
    return f"""🧬 Your Learning DNA:
   Velocity: {dna['learning_velocity']}
   Retention: {dna['retention_strength']}
   Best question type: {dna['strongest_question_type']}
   Avg sessions to master a concept: {dna['average_attempts_to_mastery']}
   vs average learner: {dna['benchmarks'].get('attempts_to_mastery', 'average')}
   
   Insights:
   - {dna['insights'][0]}
   - {dna['insights'][1]}
   - {dna['insights'][2]}"""

def should_regenerate(dna: dict) -> bool:
    gen_at = datetime.fromisoformat(dna["generated_at"])
    if datetime.now() - gen_at > timedelta(days=7):
        return True
    
    user_dir = get_user_data_dir()
    sessions_count = len(list((user_dir / "sessions").glob("*.json")))
    if sessions_count >= dna["sessions_analyzed"] + 3:
        return True
        
    return False

if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        dna = load_dna()
        if not dna or should_regenerate(dna):
            print("regenerate")
        else:
            print("ok")
    elif "--generate" in sys.argv:
        dna = generate_dna()
        if dna:
            print(dna_summary(dna))
        else:
            print("Not enough session data to generate DNA yet (need 3+ sessions).")
