#!/usr/bin/env python3
import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
peer_comparison.py — Compares user DNA metrics to hardcoded benchmarks.
"""

BENCHMARKS = {
    "attempts_to_mastery": {"fast": 2.1, "average": 4.2, "slow": 7.8},
    "concepts_per_session": {"fast": 4.5, "average": 2.8, "slow": 1.4},
    "feynman_score": {"strong": 0.78, "average": 0.61, "weak": 0.41},
    "shortcut_rate": {"low": 0.07, "average": 0.18, "high": 0.34},
    "homework_completion": {"high": 0.89, "average": 0.71, "low": 0.43},
    "session_length": {"optimal": 35, "short": 18, "long": 62},
    "streak_record": {"top_10_percent": 21, "average": 7, "median": 4}
}

def compare_to_benchmarks(dna: dict) -> dict:
    results = {}
    
    metrics = [
        ("average_attempts_to_mastery", "attempts_to_mastery"),
        ("concepts_mastered_per_session", "concepts_per_session"),
        ("feynman_average_score", "feynman_score"),
        ("shortcut_attempt_rate", "shortcut_rate"),
        ("homework_completion_rate", "homework_completion")
    ]
    
    for dna_key, bench_key in metrics:
        user_val = dna.get(dna_key, 0)
        bench = BENCHMARKS[bench_key]
        avg = bench["average"]
        
        verdict = "average"
        if bench_key in ["attempts_to_mastery", "shortcut_rate"]:
            if user_val < avg * 0.8: verdict = "better than average"
            elif user_val > avg * 1.2: verdict = "slower than average"
        else:
            if user_val > avg * 1.2: verdict = "better than average"
            elif user_val < avg * 0.8: verdict = "below average"
            
        results[bench_key] = {
            "user": user_val,
            "average": avg,
            "verdict": verdict
        }
    
    return results

def get_comparison_report(dna: dict) -> str:
    results = compare_to_benchmarks(dna)
    
    report = ["📊 How you compare to other learners:\n"]
    for key, data in results.items():
        label = key.replace("_", " ").capitalize()
        report.append(f" {label}: {data['verdict']}")
        report.append(f" ({data['user']} vs average {data['average']})")
    
    report.append("\nOverall: You are learning at a " + 
                  ("faster than average" if results["concepts_per_session"]["user"] > BENCHMARKS["concepts_per_session"]["average"] else "steady") + 
                  " pace.")
    
    return "\n".join(report)

def get_motivational_benchmark(metric: str, user_value: float, personality: str = "adaptive") -> str:
    bench = BENCHMARKS.get(metric, BENCHMARKS["attempts_to_mastery"])
    avg = bench["average"]
    
    is_better = user_value < avg if metric in ["attempts_to_mastery", "shortcut_rate"] else user_value > avg
    
    if is_better:
        if personality == "humorous": return f"Most people take {avg} attempts. You took {user_value}. Not bad. Not bad at all."
        if personality == "strict": return f"Above benchmark: {metric}."
        return f"You're ahead of the average learner on {metric}."
    else:
        if personality == "humorous": return f"Average learners take {avg} attempts. You're taking {user_value}. There's room to grow. That's why we're here."
        if personality == "strict": return f"Below benchmark: {metric}. Improvement required."
        return f"You're slightly below average on {metric}. Let's focus there."

if __name__ == "__main__":
    from analytics.learning_dna import load_dna
    dna = load_dna()
    if dna:
        print(get_comparison_report(dna))
    else:
        print("Need DNA data first. Run with more session history.")
