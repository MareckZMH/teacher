#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path
import sys

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from users.user_manager import get_user_data_dir
from analytics.learning_dna import load_dna
from analytics.mistake_patterns import get_active_patterns
from analytics.concept_graph import build_graph

"""
portfolio_generator.py — Generates a full HTML learning portfolio.
"""

def generate_portfolio(subject: str) -> str:
    user_dir = get_user_data_dir()
    subject_file = user_dir / "subjects" / f"{subject.lower().replace(' ', '-')}.json"
    if not subject_file.exists(): return ""
    
    subj_data = json.loads(subject_file.read_text(encoding="utf-8"))
    concepts = subj_data.get("concepts", {})
    dna = load_dna() or {}
    mistakes = get_active_patterns(subject)
    
    # Calculate overall mastery
    total_concepts = len(concepts)
    mastered_count = sum(1 for c in concepts.values() if c.get("status") == "mastered")
    mastery_percent = int((mastered_count / total_concepts * 100) if total_concepts > 0 else 0)
    
    # Progress bars HTML
    progress_html = ""
    for name, c in sorted(concepts.items()):
        score = c.get("mastery_score", 0.0)
        status = c.get("status", "unknown")
        color = "#2ecc71" if status == "mastered" else "#f39c12" if status == "understood" else "#3498db" if status == "familiar" else "#95a5a6"
        progress_html += f"""
        <div class="concept-row">
            <span class="concept-name">{name}</span>
            <div class="progress-bg">
                <div class="progress-fill" style="width: {int(score*100)}%; background-color: {color};"></div>
            </div>
            <span class="concept-status">{status}</span>
        </div>"""

    # Insights HTML
    insights_html = "".join([f"<li>{insight}</li>" for insight in dna.get("insights", ["No insights generated yet."])])

    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Learning Portfolio - {subject}</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0; background: #f4f7f6; }}
        .header {{ background: #2c3e50; color: white; padding: 40px 20px; text-align: center; }}
        .container {{ max-width: 900px; margin: -40px auto 40px; padding: 20px; }}
        .card {{ background: white; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); padding: 30px; margin-bottom: 20px; }}
        h1, h2 {{ margin-top: 0; color: #2c3e50; }}
        .mastery-hero {{ font-size: 48px; font-weight: bold; color: #2ecc71; margin: 10px 0; }}
        .concept-row {{ display: flex; align-items: center; margin-bottom: 15px; gap: 15px; }}
        .concept-name {{ flex: 1; font-weight: 500; }}
        .progress-bg {{ flex: 2; height: 12px; background: #eee; border-radius: 6px; overflow: hidden; }}
        .progress-fill {{ height: 100%; border-radius: 6px; }}
        .concept-status {{ width: 100px; font-size: 0.8em; text-transform: uppercase; color: #7f8c8d; }}
        ul {{ padding-left: 20px; }}
        .dna-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
        @media (max-width: 600px) {{ .dna-grid {{ grid-template-columns: 1fr; }} }}
        @media print {{ .header {{ background: white; color: black; border-bottom: 2px solid #333; }} .card {{ box-shadow: none; border: 1px solid #eee; }} }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Learning Portfolio</h1>
        <p>{subject} • {datetime.now().strftime('%B %Y')}</p>
    </div>
    <div class="container">
        <div class="card" style="text-align: center;">
            <h2>Overall Mastery</h2>
            <div class="mastery-hero">{mastery_percent}%</div>
            <p>You have mastered {mastered_count} out of {total_concepts} concepts.</p>
        </div>

        <div class="card">
            <h2>Concept Mastery</h2>
            {progress_html}
        </div>

        <div class="dna-grid">
            <div class="card">
                <h2>Learning DNA</h2>
                <ul>{insights_html}</ul>
            </div>
            <div class="card">
                <h2>Mistake Patterns</h2>
                <ul>
                    {"".join([f"<li><b>{p['concept']}</b>: {p['mistake_type']} ({p['occurrences']} times)</li>" for p in mistakes[:5]]) if mistakes else "<li>No recurring mistakes tracked.</li>"}
                </ul>
            </div>
        </div>

        <div class="card">
            <h2>Next Steps</h2>
            <p>Focus on concepts marked as 'familiar' or 'understood' to bridge the gap to full mastery. Your current velocity is <b>{dna.get('learning_velocity', 'normal')}</b>.</p>
        </div>
    </div>
</body>
</html>
"""
    output_path = Path.home() / "teacher-sessions" / f"portfolio_{subject.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.html"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return str(output_path)

def generate_all_portfolios() -> list[str]:
    user_dir = get_user_data_dir()
    subjects_dir = user_dir / "subjects"
    paths = []
    for f in subjects_dir.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            subject = data.get("subject", f.stem)
            paths.append(generate_portfolio(subject))
        except:
            continue
    return paths

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(generate_portfolio(sys.argv[1]))
    else:
        for p in generate_all_portfolios():
            print(p)
