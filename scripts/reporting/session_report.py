#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
session_report.py — End-of-session honest reporting.
Brutally honest. Names what you know, what you think you know, what you avoided.
Saves JSON to session history and Markdown to ~/teacher-sessions/.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from memory.memory import load_subject, load_profile, get_teacher_dir
from memory.session_manager import load_session, close_session, list_sessions
from learning.mastery_model import get_mastery_summary, apply_decay
from learning.progress_tracker import (get_weak_concepts, get_avoided_concepts,
                                        get_session_progress)
from learning.scheduler import queue_stats

log = logging.getLogger(__name__)

REPORT_DIR = Path.home() / "teacher-sessions"


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_report(session: dict, subject: str) -> dict:
    """Build the full report dict from session data and subject memory."""
    if session is None:
        # If no session provided, try to load the latest one for this subject
        sessions = list_sessions(subject)
        if sessions:
            # Sort by date descending and pick first
            sessions.sort(key=lambda s: s.get("date", ""), reverse=True)
            session = sessions[0]
        else:
            session = {}

    try:
        data = load_subject(subject)
        concepts = data.get("concepts", {})
    except Exception:
        concepts = {}

    # Categorize concepts
    what_you_know = []
    what_you_think = []
    what_you_dont_know = []

    for name, c in concepts.items():
        score = c.get("mastery_score", 0.0)
        last_seen = c.get("last_seen")
        decayed = apply_decay(score, last_seen) if last_seen else score
        status = c.get("status", "unknown")
        avoided = c.get("avoided", False)

        if score >= 0.81:
            what_you_know.append(name)
        elif status == "understood" and (decayed < 0.65 or avoided):
            what_you_think.append({
                "concept": name,
                "reason": "understood but evidence is thin or you've avoided it before"
                if avoided else "understood but score has decayed — needs review"
            })
        elif score < 0.5:
            what_you_dont_know.append(name)

    avoided_concepts = get_avoided_concepts(subject)
    weak_concepts = get_weak_concepts(subject)

    # Session highlights
    q_asked = session.get("questions_asked", 0)
    correct = session.get("correct_answers", 0)
    shortcuts = session.get("avoided_answers", 0)
    accuracy = round(correct / q_asked, 3) if q_asked > 0 else 0.0
    shortcut_ratio = round(shortcuts / q_asked, 3) if q_asked > 0 else 0.0

    # Progress
    try:
        progress = get_session_progress(subject, session.get("events", []))
    except Exception:
        progress = {}

    hardest = progress.get("weakest_concept")
    best = progress.get("strongest_concept")

    # Next session focus
    next_focus = []
    for c in avoided_concepts:
        if c not in next_focus:
            next_focus.append(c)
    for c in weak_concepts:
        if c not in next_focus:
            next_focus.append(c)
    next_focus = next_focus[:3]

    # SR stats
    try:
        sr = queue_stats(subject)
        review_due = sr.get("due_today", 0) + sr.get("overdue", 0)
    except Exception:
        review_due = 0

    # Honest verdict
    verdict = _build_verdict(accuracy, shortcut_ratio, shortcuts,
                             hardest, session)

    return {
        "session_id": session.get("session_id", ""),
        "subject": subject,
        "date": session.get("date", datetime.now().isoformat()),
        "duration_minutes": session.get("duration_minutes", -1),
        "what_you_know": what_you_know,
        "what_you_think_you_know": what_you_think,
        "what_you_dont_know": what_you_dont_know,
        "what_you_avoided": avoided_concepts,
        "session_highlights": {
            "best_concept": best,
            "hardest_concept": hardest,
            "questions_asked": q_asked,
            "accuracy_rate": accuracy,
            "feynman_done": session.get("feynman_done", False),
            "warmup_done": session.get("warmup_done", False),
            "shortcut_attempts": shortcuts,
        },
        "next_session_focus": next_focus,
        "honest_verdict": verdict,
        "review_due_count": review_due,
    }


def _build_verdict(accuracy: float, shortcut_ratio: float, shortcuts: int,
                   hardest: str | None, session: dict) -> str:
    """Build the honest verdict paragraph. Always specific, never vague."""
    if accuracy >= 0.8 and shortcut_ratio == 0:
        return (
            "Strong session. You engaged honestly and it shows. "
            "No shortcuts, solid answers. Keep this up."
        )
    if accuracy >= 0.6 and shortcut_ratio < 0.2:
        return (
            "Decent session. Some gaps remain — see weak concepts above. "
            "You're making progress but there's no coasting yet."
        )
    if shortcut_ratio >= 0.3:
        return (
            f"You tried to shortcut {shortcuts} time(s) this session. "
            "The concepts you avoided are still waiting. "
            "They won't disappear because you skipped them — they'll just show up "
            "harder next time."
        )
    if accuracy < 0.4 and hardest:
        return (
            f"Hard session. That's fine — struggle is where learning actually happens. "
            f"Focus on {hardest} before next session. Understand that one thing deeply "
            "and the rest will start making more sense."
        )
    if accuracy < 0.4:
        return (
            "Hard session. Accuracy was low but you stayed in it. "
            "Review the weak concepts above before next session."
        )
    return (
        "Mixed session. Progress was made but consistency is missing. "
        "Pick one concept from the weak list and master it completely "
        "before touching anything new."
    )


# ---------------------------------------------------------------------------
# Markdown renderer
# ---------------------------------------------------------------------------

def render_markdown(report: dict) -> str:
    """Render report dict as clean readable Markdown."""
    subject = report["subject"].replace("-", " ").title()
    date = report["date"][:10]
    duration = report.get("duration_minutes", -1)
    highlights = report.get("session_highlights", {})
    accuracy_pct = round(highlights.get("accuracy_rate", 0) * 100)

    lines = [
        f"# Session Report — {subject} — {date}",
        f"",
        f"**Duration:** {duration} min  |  **Accuracy:** {accuracy_pct}%  |  "
        f"**Questions:** {highlights.get('questions_asked', 0)}",
        f"",
        f"---",
        f"",
        f"## ✅ What You Actually Know",
    ]

    know = report.get("what_you_know", [])
    if know:
        for c in know:
            lines.append(f"- {c}")
    else:
        lines.append("Nothing mastered yet — keep going.")

    lines += [
        "",
        "## ⚠️ What You Think You Know (but evidence is thin)",
    ]
    think = report.get("what_you_think_you_know", [])
    if think:
        for item in think:
            lines.append(f"- **{item['concept']}** — {item['reason']}")
    else:
        lines.append("Nothing in this category — good.")

    lines += [
        "",
        "## ❌ What You Don't Know Yet",
    ]
    dont = report.get("what_you_dont_know", [])
    if dont:
        for c in dont:
            lines.append(f"- {c}")
    else:
        lines.append("No concepts in the red zone.")

    lines += [
        "",
        "## 👻 What You Avoided",
    ]
    avoided = report.get("what_you_avoided", [])
    if avoided:
        for c in avoided:
            lines.append(f"- {c}")
    else:
        lines.append("Nothing avoided — good.")

    lines += [
        "",
        "## 🎯 Next Session Priority",
    ]
    focus = report.get("next_session_focus", [])
    if focus:
        for i, c in enumerate(focus, 1):
            lines.append(f"{i}. {c}")
    else:
        lines.append("No priority items — keep progressing through the curriculum.")

    lines += [
        "",
        "## 🪞 Honest Verdict",
        "",
        report.get("honest_verdict", ""),
        "",
        "---",
        f"*{report.get('review_due_count', 0)} concepts due for review. "
        "Run warmup at next session start.*",
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Save and cumulative
# ---------------------------------------------------------------------------

def save_report(report: dict, session: dict, subject: str) -> str:
    """Save JSON session + Markdown report. Returns Markdown file path."""
    # Close session with honest verdict as summary
    try:
        close_session(session, summary=report.get("honest_verdict", ""))
    except Exception as e:
        log.warning("close_session failed: %s", e)

    # Save Markdown
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    date_str = report["date"][:10]
    slug = subject.lower().replace(" ", "-")
    md_path = REPORT_DIR / f"{slug}_{date_str}.md"

    try:
        md_path.write_text(render_markdown(report), encoding="utf-8")
    except Exception as e:
        log.warning("Could not write markdown report: %s", e)

    return str(md_path)


def get_cumulative_report(subject: str) -> dict:
    """Aggregate stats across all sessions for a subject."""
    sessions = list_sessions(subject)
    if not sessions:
        return {"subject": subject, "total_sessions": 0}

    total_duration = 0
    total_questions = 0
    total_correct = 0
    total_shortcuts = 0

    for s in sessions:
        dur = s.get("duration_minutes", 0)
        total_duration += dur if dur > 0 else 0
        total_questions += s.get("questions_asked", 0)
        total_correct += s.get("correct_answers", 0)
        total_shortcuts += s.get("avoided_answers", 0)

    dates = sorted(s.get("date", "") for s in sessions)
    accuracy = round(total_correct / total_questions, 3) if total_questions else 0.0

    # Concept status
    try:
        data = load_subject(subject)
        concepts = data.get("concepts", {})
        mastered = [n for n, c in concepts.items() if c.get("status") == "mastered"]
        weak = [n for n, c in concepts.items() if c.get("weak")]
    except Exception:
        mastered = []
        weak = []

    return {
        "subject": subject,
        "total_sessions": len(sessions),
        "total_duration_minutes": total_duration,
        "total_questions": total_questions,
        "overall_accuracy": accuracy,
        "total_shortcut_attempts": total_shortcuts,
        "concepts_mastered": mastered,
        "concepts_still_weak": weak,
        "first_session": dates[0][:10] if dates else None,
        "last_session": dates[-1][:10] if dates else None,
    }


if __name__ == "__main__":
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="Generate session report.")
    parser.add_argument("subject", help="Subject to report on.")
    parser.add_argument("--session-id", help="Specific session ID.")
    args = parser.parse_args()

    # Load session if ID provided, otherwise generate_report will find latest
    target_session = None
    if args.session_id:
        try:
            target_session = load_session(args.subject, args.session_id)
        except Exception:
            pass

    report = generate_report(target_session, args.subject)
    print(render_markdown(report))
