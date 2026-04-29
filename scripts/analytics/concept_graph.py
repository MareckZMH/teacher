#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path
import sys

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from users.user_manager import get_user_data_dir

"""
concept_graph.py — Maps concept dependencies and exports interactive HTML.
"""

def build_graph(subject: str) -> dict:
    user_dir = get_user_data_dir()
    subject_file = user_dir / "subjects" / f"{subject.lower().replace(' ', '-')}.json"
    
    if not subject_file.exists():
        return {"subject": subject, "nodes": [], "edges": []}
        
    data = json.loads(subject_file.read_text(encoding="utf-8"))
    concepts = data.get("concepts", {})
    curriculum = data.get("curriculum", [])
    
    nodes = []
    edges = []
    
    # Map units and concepts
    concept_to_unit = {}
    for i, unit in enumerate(curriculum):
        unit_num = i + 1
        for concept_name in unit.get("concepts", []):
            concept_to_unit[concept_name] = unit_num
            
    for name, c in concepts.items():
        nodes.append({
            "id": name,
            "label": name,
            "mastery_score": c.get("mastery_score", 0.0),
            "status": c.get("status", "unknown"),
            "unit": concept_to_unit.get(name, 0)
        })
        
    # Build edges based on unit ordering and prerequisites
    # (Simplified for now: sequential units "require" previous unit concepts)
    sorted_concepts = sorted(nodes, key=lambda x: x["unit"])
    for i in range(len(sorted_concepts)):
        for j in range(i + 1, len(sorted_concepts)):
            c1 = sorted_concepts[i]
            c2 = sorted_concepts[j]
            if c1["unit"] < c2["unit"]:
                edges.append({
                    "from": c1["id"],
                    "to": c2["id"],
                    "type": "requires",
                    "strength": 0.8
                })
            elif c1["unit"] == c2["unit"]:
                edges.append({
                    "from": c1["id"],
                    "to": c2["id"],
                    "type": "related",
                    "strength": 0.5
                })

    graph = {
        "subject": subject,
        "updated_at": datetime.now().isoformat(),
        "nodes": nodes,
        "edges": edges
    }
    
    graph_dir = user_dir / "concept_graphs"
    graph_dir.mkdir(parents=True, exist_ok=True)
    (graph_dir / f"{subject}.json").write_text(json.dumps(graph, indent=2), encoding="utf-8")
    
    return graph

def update_graph_scores(subject: str) -> dict:
    return build_graph(subject) # Rebuild for now to keep it simple

def is_ready_to_learn(subject: str, concept: str) -> bool:
    user_dir = get_user_data_dir()
    graph_file = user_dir / "concept_graphs" / f"{subject}.json"
    if not graph_file.exists():
        build_graph(subject)
    
    graph = json.loads(graph_file.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in graph["nodes"]}
    edges = graph["edges"]
    
    prereqs = [e["from"] for e in edges if e["to"] == concept and e["type"] == "requires"]
    for p in prereqs:
        if nodes.get(p, {}).get("status") not in ["understood", "mastered"]:
            return False
    return True

def export_graph_html(subject: str) -> str:
    graph = build_graph(subject)
    
    nodes_js = json.dumps(graph["nodes"])
    edges_js = json.dumps(graph["edges"])
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Concept Graph - {subject}</title>
    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <style type="text/css">
        #mynetwork {{
            width: 100%;
            height: 600px;
            border: 1px solid lightgray;
            background-color: #f9f9f9;
        }}
        body {{ font-family: sans-serif; }}
        .legend {{ margin-top: 10px; display: flex; gap: 20px; }}
        .legend-item {{ display: flex; align-items: center; gap: 5px; }}
        .box {{ width: 20px; height: 20px; border-radius: 3px; }}
    </style>
</head>
<body>
    <h2>Concept Dependency Graph: {subject}</h2>
    <div id="mynetwork"></div>
    <div class="legend">
        <div class="legend-item"><div class="box" style="background-color: #gray;"></div> Unknown</div>
        <div class="legend-item"><div class="box" style="background-color: #blue;"></div> Familiar</div>
        <div class="legend-item"><div class="box" style="background-color: #orange;"></div> Understood</div>
        <div class="legend-item"><div class="box" style="background-color: #green;"></div> Mastered</div>
    </div>

    <script type="text/javascript">
        const nodesData = {nodes_js};
        const edgesData = {edges_js};

        const nodes = new vis.DataSet(nodesData.map(n => ({{
            id: n.id,
            label: n.label,
            color: n.status === 'mastered' ? '#green' : 
                   n.status === 'understood' ? '#orange' :
                   n.status === 'familiar' ? '#blue' : '#gray',
            font: {{ color: 'white' }}
        }})));

        const edges = new vis.DataSet(edgesData.map(e => ({{
            from: e.from,
            to: e.to,
            arrows: e.type === 'requires' ? 'to' : '',
            dashes: e.type === 'related',
            label: e.type
        }})));

        const container = document.getElementById('mynetwork');
        const data = {{ nodes: nodes, edges: edges }};
        const options = {{
            physics: {{ enabled: true, solver: 'forceAtlas2Based' }},
            layout: {{ improvedLayout: true }}
        }};
        const network = new vis.Network(container, data, options);
    </script>
</body>
</html>
"""
    output_path = Path.home() / "teacher-sessions" / f"{subject}_graph.html"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return str(output_path)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        subject = sys.argv[1]
        path = export_graph_html(subject)
        print(path)
