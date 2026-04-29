#!/usr/bin/env python3
"""
example_plugin.py — A working example plugin for the teacher skill.
"""

def get_question(concept: str, difficulty: int = 1) -> dict:
    """Returns a real-world case study scaffold."""
    return {
        "question_type": "real_world_case",
        "template": f"Imagine you are at a large company and they are facing [PROBLEM] that relates to {concept}. How would you solve it?",
        "follow_up": "What is the biggest risk in that solution?",
        "hint": f"Focus on how {concept} specifically addresses the scale of the problem.",
        "expected_keywords": [concept.lower()]
    }

if __name__ == "__main__":
    import json
    print(json.dumps(get_question("Python Decorators")))
