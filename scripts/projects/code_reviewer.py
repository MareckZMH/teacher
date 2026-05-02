#!/usr/bin/env python3
"""
code_reviewer.py — Strict senior developer code review engine.
Reviews user's code for correctness, best practices, naming,
edge cases, and what they did well specifically.
"""

import sys
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# ---------------------------------------------------------------------------
# Review categories
# ---------------------------------------------------------------------------

REVIEW_CATEGORIES = [
    "correctness",
    "naming",
    "edge_cases",
    "best_practices",
    "readability",
    "security",
    "performance"
]

# Code smell patterns (language-agnostic heuristics)
CODE_SMELLS = {
    "var_keyword": {
        "pattern": r"\bvar\b",
        "message": "Use 'const' or 'let' instead of 'var'.",
        "severity": "medium"
    },
    "console_log": {
        "pattern": r"console\.log\(",
        "message": "Remove console.log before shipping. "
                   "Use proper logging.",
        "severity": "low"
    },
    "any_type": {
        "pattern": r":\s*any\b",
        "message": "Avoid 'any' type — defeats the purpose of TypeScript.",
        "severity": "high"
    },
    "empty_catch": {
        "pattern": r"catch\s*\([^)]*\)\s*\{\s*\}",
        "message": "Empty catch block. Handle the error or at least log it.",
        "severity": "high"
    },
    "magic_numbers": {
        "pattern": r"(?<!['\"])\b(?!0|1)\d{2,}\b(?!['\"])",
        "message": "Magic number detected. Extract to a named constant.",
        "severity": "medium"
    },
    "todo_left": {
        "pattern": r"//\s*TODO|#\s*TODO",
        "message": "TODO left in code. "
                   "Either fix it or create a tracked issue.",
        "severity": "low"
    },
    "long_function": {
        "pattern": None,   # checked by line count
        "message": "Function is too long. "
                   "Consider breaking it into smaller functions.",
        "severity": "medium"
    }
}

# Good practices to praise (look for these)
GOOD_PATTERNS = {
    "const_usage": r"\bconst\b",
    "error_handling": r"try\s*\{|catch\s*\(|\.catch\(",
    "early_return": r"if\s*\([^)]+\)\s*return",
    "descriptive_names": None,   # checked heuristically
    "comments_present": r"//[^\n]{10,}|#[^\n]{10,}|/\*[\s\S]*?\*/",
    "async_await": r"\basync\b.*\bawait\b",
    "destructuring": r"\{[^}]+\}\s*=",
    "type_annotations": r":\s*(string|number|boolean|void|Promise)"
}


# ---------------------------------------------------------------------------
# Review engine
# ---------------------------------------------------------------------------

def review_code(code: str, language: str = "javascript",
                concept: str = "",
                personality: str = "adaptive") -> dict:
    """
    Review user's code.
    Returns structured review with issues, praise, and verdict.
    """
    issues = []
    praise = []
    lines = code.splitlines()

    # Run smell detection
    for smell_name, smell_data in CODE_SMELLS.items():
        if smell_data["pattern"] is None:
            continue
        try:
            matches = re.findall(smell_data["pattern"], code)
            if matches:
                issues.append({
                    "category": "best_practices",
                    "severity": smell_data["severity"],
                    "message": smell_data["message"],
                    "smell": smell_name
                })
        except re.error:
            continue

    # Check long functions (>30 lines heuristic)
    if len(lines) > 30:
        # Count function definitions
        func_count = len(re.findall(
            r"function\s+\w+|=>\s*\{|def\s+\w+", code
        ))
        if func_count <= 1:
            issues.append({
                "category": "readability",
                "severity": "medium",
                "message": CODE_SMELLS["long_function"]["message"],
                "smell": "long_function"
            })

    # Edge case checks
    if not re.search(r"if\s*\([^)]+\)|try\s*\{", code):
        issues.append({
            "category": "edge_cases",
            "severity": "medium",
            "message": "No conditional checks or error handling visible. "
                       "What happens with bad input?",
            "smell": "no_error_handling"
        })

    # Praise detection
    for pattern_name, pattern in GOOD_PATTERNS.items():
        if pattern is None:
            continue
        try:
            if re.search(pattern, code):
                praise.append(pattern_name)
        except re.error:
            continue

    # Naming quality heuristic
    identifiers = re.findall(r"\b[a-z][a-zA-Z]{4,}\b", code)
    if len(identifiers) >= 3:
        praise.append("descriptive_names")

    # Build score
    high_issues = len([i for i in issues if i["severity"] == "high"])
    med_issues = len([i for i in issues if i["severity"] == "medium"])
    score = max(0.0, 1.0 - (high_issues * 0.25) - (med_issues * 0.1))

    verdict = _build_verdict(score, issues, praise,
                              concept, personality)

    return {
        "score": round(score, 2),
        "issues": issues,
        "praise": praise,
        "verdict": verdict,
        "passes_review": score >= 0.65,
        "must_fix": [i for i in issues if i["severity"] == "high"]
    }


def _build_verdict(score: float, issues: list,
                   praise: list, concept: str,
                   personality: str) -> str:
    """Build the code review verdict."""
    issue_count = len(issues)
    praise_count = len(praise)

    if score >= 0.85:
        if personality == "humorous":
            return (f"Solid code. I looked for problems and "
                    f"barely found any. "
                    f"{'Good ' + concept + ' usage.' if concept else ''} "
                    f"This is what it looks like when you actually understand "
                    f"what you're building.")
        elif personality == "strict":
            return (f"Code passes review. "
                    f"{issue_count} minor issue(s). "
                    f"Address them.")
        else:
            return (f"Good work. The code is clean and shows "
                    f"real understanding of {concept}. "
                    f"{issue_count} thing(s) to improve.")

    elif score >= 0.65:
        if personality == "humorous":
            return (f"It works, which is a start. "
                    f"But I found {issue_count} issue(s) that need fixing. "
                    f"'Works on my machine' is not the same as good code.")
        elif personality == "strict":
            return (f"Conditionally passes. "
                    f"{issue_count} issue(s) must be addressed "
                    f"before this is acceptable.")
        else:
            return (f"Decent attempt. "
                    f"{issue_count} issue(s) to work through. "
                    f"Fix the high-severity ones before moving on.")

    else:
        if personality == "humorous":
            return (f"I appreciate the effort. I do. "
                    f"But this has {issue_count} issue(s) and "
                    f"needs a rewrite. "
                    f"The good news: you now know exactly what's wrong.")
        elif personality == "strict":
            return (f"Does not pass review. "
                    f"{issue_count} significant issue(s). "
                    f"Rewrite required.")
        else:
            return (f"This needs more work. "
                    f"{issue_count} issue(s) found. "
                    f"Let's go through them one by one "
                    f"and you'll fix each one yourself.")


def format_review(review: dict) -> str:
    """Format review for agent to deliver."""
    lines = ["🔍 Code Review"]
    lines.append("")

    if review["praise"]:
        lines.append("✅ What you did well:")
        praise_messages = {
            "const_usage": "Using const/let appropriately",
            "error_handling": "Error handling is present",
            "early_return": "Early returns keep the code flat",
            "descriptive_names": "Variable names are descriptive",
            "comments_present": "Code has meaningful comments",
            "async_await": "Proper async/await usage",
            "destructuring": "Good use of destructuring",
            "type_annotations": "Type annotations present"
        }
        for p in review["praise"]:
            msg = praise_messages.get(p, p.replace("_", " "))
            lines.append(f"  • {msg}")
        lines.append("")

    if review["issues"]:
        lines.append("⚠️ Issues to fix:")
        for issue in review["issues"]:
            sev = {"high": "🔴", "medium": "🟡",
                   "low": "🟢"}.get(issue["severity"], "•")
            lines.append(f"  {sev} {issue['message']}")
        lines.append("")

    lines.append(f"Verdict: {review['verdict']}")

    if not review["passes_review"]:
        lines.append("")
        lines.append("Fix the issues above and show me the updated code.")

    return "\n".join(lines)


def get_must_fix_prompt(must_fix: list) -> str:
    """Returns prompt for must-fix issues."""
    if not must_fix:
        return ""
    items = "\n".join(f"- {i['message']}" for i in must_fix)
    return (
        f"Before we continue, fix these:\n\n{items}\n\n"
        f"These aren't optional. Show me the corrected code."
    )
