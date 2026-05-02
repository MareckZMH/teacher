#!/usr/bin/env python3
"""
project_report.py — Project completion report and post-project learning map.
Generates a full HTML report celebrating what was built and what was learned.
"""

import sys
import json
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from users.user_manager import get_user_data_dir
from projects.project_memory import load_project
from projects.milestone_tracker import get_completion_stats

REPORT_DIR = Path.home() / "teacher-sessions"


# ---------------------------------------------------------------------------
# Post-project learning map
# ---------------------------------------------------------------------------

def get_learning_map(project: dict,
                     subject_data: dict | None = None) -> dict:
    """
    Generate what to learn next after completing the project.
    Based on: concepts touched but not mastered, natural next steps,
    strengths shown, adjacent technologies.
    """
    concepts_taught = project.get("concepts_taught", [])
    concepts_debt = project.get("concepts_used_not_taught", [])
    stack = project.get("stack", [])
    decisions = project.get("decisions_made", [])

    # Concepts touched but still weak
    weak_concepts = []
    if subject_data:
        for name, c in subject_data.get("concepts", {}).items():
            if (name in concepts_taught and
                    c.get("mastery_score", 0.0) < 0.7):
                weak_concepts.append(name)

    # Natural next steps based on stack
    next_steps_map = {
        "html": ["css_animations", "accessibility", "seo_basics"],
        "css": ["sass", "css_architecture", "design_systems"],
        "javascript": ["typescript", "testing", "performance"],
        "react": ["state_management", "testing_react",
                  "performance_optimization"],
        "react native": ["native_modules", "app_store_deployment",
                         "offline_first"],
        "node": ["databases", "authentication", "deployment"],
        "python": ["testing", "async_python", "type_hints"],
        "sql": ["query_optimization", "database_design",
                "transactions"],
    }

    next_steps = []
    for tech in stack:
        tech_lower = tech.lower()
        for key, steps in next_steps_map.items():
            if key in tech_lower:
                next_steps.extend(steps)

    # Strengths from decisions made
    strengths = []
    for d in decisions:
        if d.get("reason"):
            strengths.append(
                f"You made a deliberate decision about {d['decision']}"
            )

    return {
        "concepts_to_solidify": weak_concepts[:5],
        "concepts_debt_remaining": concepts_debt,
        "natural_next_steps": list(set(next_steps))[:6],
        "strengths_shown": strengths[:3],
        "suggested_next_project": _suggest_next_project(stack, project)
    }


def _suggest_next_project(stack: list, project: dict) -> str:
    """Suggest the logical next project based on stack and current build."""
    stack_lower = [s.lower() for s in stack]
    name = project.get("name", "").lower()

    if "react native" in " ".join(stack_lower):
        return "Add offline support and device features to this app"
    if "react" in " ".join(stack_lower):
        return "Add a backend API to make this full-stack"
    if "html" in " ".join(stack_lower) and "portfolio" in name:
        return "Build a blog with a CMS — same skills, more complexity"
    if "python" in " ".join(stack_lower):
        return "Add a REST API layer to expose your data"
    if "node" in " ".join(stack_lower):
        return "Add WebSockets for real-time features"
    return "Take this project further — add one feature you didn't have time for"


# ---------------------------------------------------------------------------
# HTML report generator
# ---------------------------------------------------------------------------

def generate_completion_report(project: dict,
                                subject_data: dict | None = None,
                                personality: str = "adaptive") -> str:
    """
    Generate full HTML completion report.
    Returns file path of generated HTML.
    """
    stats = get_completion_stats(project)
    learning_map = get_learning_map(project, subject_data)
    verdict = _build_completion_verdict(stats, personality)

    html = _render_html(project, stats, learning_map, verdict)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    slug = project["slug"]
    path = REPORT_DIR / f"{slug}_completion_{date_str}.html"
    path.write_text(html, encoding="utf-8")
    return str(path)


def _build_completion_verdict(stats: dict,
                               personality: str) -> str:
    phases = stats["total_phases"]
    done = stats["phases_done"]
    explained = stats["phases_explained"]
    sessions = stats["sessions"]
    user_wrote = stats["user_wrote_count"]
    concepts = stats["concepts_taught"]

    explained_pct = round(explained / done * 100) if done > 0 else 0

    if personality == "humorous":
        return (
            f"You built {done} phases across {sessions} sessions. "
            f"{user_wrote} things you wrote yourself — not copy-pasted, "
            f"not AI-generated. Yours. "
            f"You could explain {explained_pct}% of it. "
            f"That's the number that matters. "
            f"Not everyone who builds something understands it. "
            f"You do. Or at least {explained_pct}% of it. "
            f"The rest is homework."
        )
    elif personality == "strict":
        return (
            f"{done}/{phases} phases complete. "
            f"{sessions} sessions. "
            f"{concepts} concepts taught. "
            f"{explained_pct}% explanation rate. "
            f"Project complete."
        )
    else:
        return (
            f"You built {done} phases in {sessions} sessions. "
            f"Learned {concepts} concepts along the way. "
            f"Could explain {explained_pct}% of what you built. "
            f"That's real learning — not a tutorial you followed, "
            f"something you built and understand."
        )


def _render_html(project: dict, stats: dict,
                 learning_map: dict, verdict: str) -> str:
    """Render the full HTML completion report."""

    name = project["name"]
    goal = project.get("goal", "")
    stack = ", ".join(project.get("stack", []))
    deploy_url = project.get("deploy_url", "")
    date = datetime.now().strftime("%B %d, %Y")
    sessions = stats["sessions"]
    concepts = stats["concepts_taught"]
    decisions = len(project.get("decisions_made", []))
    user_wrote = stats["user_wrote_count"]
    agent_wrote = stats["agent_wrote_count"]

    # Milestones rows
    milestone_rows = ""
    for m in project.get("milestones", []):
        status = "✅" if m["status"] == "done" else "⬜"
        explained = "✅" if m.get("can_explain") else "❌"
        committed = "✅" if m.get("committed") else "❌"
        milestone_rows += (
            f"<tr>"
            f"<td>{status} Phase {m['number']}: {m['title']}</td>"
            f"<td>{explained}</td>"
            f"<td>{committed}</td>"
            f"</tr>\n"
        )

    # Concepts list
    concepts_html = "".join(
        f'<span class="tag">{c}</span>'
        for c in project.get("concepts_taught", [])
    )

    # Decisions list
    decisions_html = ""
    for d in project.get("decisions_made", [])[:5]:
        decisions_html += (
            f"<li><strong>{d['decision']}</strong>: "
            f"chose {d['chosen']} — {d['reason']}</li>"
        )

    # Next steps
    next_steps_html = "".join(
        f"<li>{step}</li>"
        for step in learning_map.get("natural_next_steps", [])
    )

    # Weaknesses
    weak_html = "".join(
        f"<li>{c}</li>"
        for c in learning_map.get("concepts_to_solidify", [])
    )

    deploy_section = ""
    if deploy_url:
        deploy_section = (
            f'<p>🌐 Live at: '
            f'<a href="{deploy_url}">{deploy_url}</a></p>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{name} — Project Completion Report</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont,
                 'Segoe UI', sans-serif;
    background: #f8f9fa; color: #212529;
    line-height: 1.6;
  }}
  header {{
    background: #1a1a2e; color: white;
    padding: 3rem 2rem; text-align: center;
  }}
  header h1 {{ font-size: 2.5rem; margin-bottom: 0.5rem; }}
  header p {{ opacity: 0.8; font-size: 1.1rem; }}
  .badge {{
    display: inline-block;
    background: #16213e; color: #e2e8f0;
    padding: 0.25rem 0.75rem;
    border-radius: 9999px;
    font-size: 0.85rem; margin: 0.25rem;
  }}
  .container {{
    max-width: 900px; margin: 0 auto;
    padding: 2rem 1rem;
  }}
  .card {{
    background: white; border-radius: 12px;
    padding: 1.5rem; margin-bottom: 1.5rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  }}
  .card h2 {{
    font-size: 1.25rem; margin-bottom: 1rem;
    color: #1a1a2e; border-bottom: 2px solid #f0f0f0;
    padding-bottom: 0.5rem;
  }}
  .stats-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 1rem; margin-bottom: 1.5rem;
  }}
  .stat {{
    background: #1a1a2e; color: white;
    border-radius: 10px; padding: 1rem;
    text-align: center;
  }}
  .stat .number {{
    font-size: 2rem; font-weight: bold;
    color: #63b3ed;
  }}
  .stat .label {{
    font-size: 0.8rem; opacity: 0.8;
    margin-top: 0.25rem;
  }}
  table {{
    width: 100%; border-collapse: collapse;
  }}
  th, td {{
    padding: 0.75rem; text-align: left;
    border-bottom: 1px solid #f0f0f0;
    font-size: 0.9rem;
  }}
  th {{ background: #f8f9fa; font-weight: 600; }}
  .tag {{
    display: inline-block;
    background: #ebf4ff; color: #2b6cb0;
    padding: 0.2rem 0.6rem;
    border-radius: 6px;
    font-size: 0.8rem; margin: 0.2rem;
  }}
  .verdict {{
    background: #1a1a2e; color: #e2e8f0;
    border-radius: 12px; padding: 1.5rem;
    font-size: 1.05rem; line-height: 1.7;
    margin-bottom: 1.5rem;
  }}
  ul {{ padding-left: 1.5rem; }}
  li {{ margin-bottom: 0.4rem; }}
  .next-project {{
    background: #ebf8ff; border-left: 4px solid #63b3ed;
    padding: 1rem; border-radius: 0 8px 8px 0;
    margin-top: 1rem;
  }}
  @media print {{
    body {{ background: white; }}
    .card {{ box-shadow: none;
             border: 1px solid #e2e8f0; }}
  }}
  @media (max-width: 600px) {{
    header h1 {{ font-size: 1.8rem; }}
    .stats-grid {{
      grid-template-columns: repeat(2, 1fr);
    }}
  }}
</style>
</head>
<body>

<header>
  <h1>🏆 {name}</h1>
  <p>Project Completion Report — {date}</p>
  <br>
  <span class="badge">📚 {stack}</span>
  <span class="badge">⚡ {sessions} sessions</span>
  <span class="badge">🧠 {concepts} concepts</span>
  {f'<span class="badge">🌐 Deployed</span>' if deploy_url else ''}
</header>

<div class="container">

  <!-- Stats -->
  <div class="stats-grid">
    <div class="stat">
      <div class="number">{sessions}</div>
      <div class="label">Sessions</div>
    </div>
    <div class="stat">
      <div class="number">{concepts}</div>
      <div class="label">Concepts Learned</div>
    </div>
    <div class="stat">
      <div class="number">{user_wrote}</div>
      <div class="label">Things You Built</div>
    </div>
    <div class="stat">
      <div class="number">{decisions}</div>
      <div class="label">Decisions Made</div>
    </div>
  </div>

  <!-- Verdict -->
  <div class="verdict">
    🪞 {verdict}
  </div>

  <!-- Goal -->
  <div class="card">
    <h2>🎯 What You Set Out to Build</h2>
    <p>{goal}</p>
    {deploy_section}
  </div>

  <!-- Milestones -->
  <div class="card">
    <h2>📍 Project Phases</h2>
    <table>
      <thead>
        <tr>
          <th>Phase</th>
          <th>Can Explain</th>
          <th>Committed</th>
        </tr>
      </thead>
      <tbody>
        {milestone_rows}
      </tbody>
    </table>
  </div>

  <!-- Concepts -->
  <div class="card">
    <h2>🧠 Concepts Learned Through This Project</h2>
    <div>{concepts_html if concepts_html else
         '<p>No concepts tracked.</p>'}</div>
  </div>

  <!-- Decisions -->
  {f'''<div class="card">
    <h2>⚖️ Architecture Decisions You Made</h2>
    <ul>{decisions_html}</ul>
  </div>''' if decisions_html else ''}

  <!-- What breaks -->
  {f'''<div class="card">
    <h2>🔨 What Would Break This (Your Answers)</h2>
    <ul>
      {"".join(f"<li><strong>{w['feature']}</strong>: {w['answer']}</li>"
               for w in project.get("what_would_break", [])[:5])}
    </ul>
  </div>''' if project.get("what_would_break") else ''}

  <!-- Learning map -->
  <div class="card">
    <h2>🗺️ What to Learn Next</h2>

    {f'''<h3 style="margin-bottom:0.5rem;font-size:1rem;">
      Still needs work:</h3>
    <ul>{weak_html}</ul><br>''' if weak_html else ''}

    <h3 style="margin-bottom:0.5rem;font-size:1rem;">
      Natural next steps:</h3>
    <ul>{next_steps_html}</ul>

    <div class="next-project">
      <strong>Suggested next project:</strong><br>
      {learning_map.get('suggested_next_project', '')}
    </div>
  </div>

</div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Text summary for agent to read aloud
# ---------------------------------------------------------------------------

def get_verbal_summary(project: dict,
                        stats: dict,
                        personality: str = "adaptive") -> str:
    """Short verbal summary agent reads at session end."""
    name = project["name"]
    sessions = stats["sessions"]
    concepts = stats["concepts_taught"]
    user_wrote = stats["user_wrote_count"]

    if personality == "humorous":
        return (
            f"'{name}' is done. {sessions} sessions. "
            f"{concepts} concepts learned. "
            f"{user_wrote} things you wrote yourself. "
            f"It exists because you built it. "
            f"Full report in ~/teacher-sessions/"
        )
    elif personality == "strict":
        return (
            f"Project '{name}' complete. "
            f"{sessions} sessions, {concepts} concepts. "
            f"Report saved."
        )
    else:
        return (
            f"'{name}' is complete. "
            f"{sessions} sessions, {concepts} concepts learned, "
            f"{user_wrote} things you built yourself. "
            f"Full HTML report saved to ~/teacher-sessions/"
        )
