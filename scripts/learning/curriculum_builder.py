import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re
import logging
import sys
from datetime import datetime
from pathlib import Path

# Standard module path handling for standalone operation
sys.path.append(str(Path(__file__).resolve().parent.parent))

from memory.memory import get_teacher_dir, load_subject, save_subject, subject_exists

log = logging.getLogger(__name__)

BOOKS_DIR = get_teacher_dir() / "books"

# Unit counts per level
LEVEL_CONFIG = {
    "beginner":     {"units": 5,  "concepts_per_unit": 4, "dense_prereqs": False},
    "intermediate": {"units": 6,  "concepts_per_unit": 5, "dense_prereqs": True},
    "advanced":     {"units": 8,  "concepts_per_unit": 6, "dense_prereqs": True},
}

# Heading patterns for book parsing
HEADING_PATTERNS = [
    re.compile(r"^#{1,3}\s+(.+)"),           # Markdown headings
    re.compile(r"^Chapter\s+\d+[:\s]+(.+)", re.IGNORECASE),
    re.compile(r"^PART\s+[IVX\d]+[:\s]+(.+)", re.IGNORECASE),
    re.compile(r"^\d+\.\s+([A-Z].+)"),        # Numbered sections
    re.compile(r"^[A-Z][A-Z\s]{4,}$"),        # ALL CAPS titles
]

def _extract_pdf_headings(pdf_path: Path) -> list:
    """SOTA Heading Extraction using pdfplumber and pypdf fallback."""
    headings = []
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            # Analyze the first 10 pages for font size changes (SOTA method)
            potential_headings = []
            for page in pdf.pages[:10]:
                words = page.extract_words(extra_attrs=["size", "fontname"])
                if not words: continue
                
                # Group words into lines and check for dominant font sizes
                current_line = []
                last_y = -1
                for word in words:
                    if abs(word['top'] - last_y) > 3 and current_line:
                        # Process line
                        line_text = " ".join([w['text'] for w in current_line])
                        avg_size = sum([w['size'] for w in current_line]) / len(current_line)
                        potential_headings.append((line_text, avg_size))
                        current_line = []
                    current_line.append(word)
                    last_y = word['top']
                
            if potential_headings:
                # Find the largest font sizes that look like titles
                max_size = max([h[1] for h in potential_headings]) if potential_headings else 0
                for text, size in potential_headings:
                    if size >= max_size * 0.8 and len(text.strip()) > 3:
                        headings.append(text.strip())
        
        if headings: return list(dict.fromkeys(headings)) # Dedup
    except Exception as e:
        log.warning("pdfplumber extraction failed, falling back to pypdf: %s", e)

    # Fallback to pypdf outline
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        outline = reader.outline
        if outline:
            def process_outline(entries):
                for entry in entries:
                    if isinstance(entry, list): process_outline(entry)
                    else: headings.append(entry.title)
            process_outline(outline)
    except Exception:
        pass
        
    return list(dict.fromkeys(headings))

def _make_unit(unit_num: int, title: str, concepts: list,
               prerequisites: list, estimated_sessions: int = 2) -> dict:
    return {
        "unit": unit_num,
        "title": title,
        "concepts": concepts,
        "prerequisites": prerequisites,
        "estimated_sessions": estimated_sessions,
        "completed": False,
        "notes": ""
    }

def _slug(subject: str) -> str:
    return subject.strip().lower().replace(" ", "-")

def build_from_topic(subject: str, topic_description: str, level: str = "beginner") -> list:
    cfg = LEVEL_CONFIG.get(level, LEVEL_CONFIG["beginner"])
    num_units = cfg["units"]
    cpp = cfg["concepts_per_unit"]
    dense = cfg["dense_prereqs"]

    unit_titles = ["Foundations", "Core Concepts", "Practical Application", "Patterns", "Advanced", "Projects", "Tradeoffs", "Mastery"]
    curriculum = []
    for i in range(1, num_units + 1):
        title = f"Unit {i}: {unit_titles[i-1] if i <= len(unit_titles) else 'Advanced ' + str(i)}"
        concepts = [f"concept_{i}_{j}" for j in range(1, cpp + 1)]
        prereqs = [f"concept_{i-1}_1"] if dense and i > 1 else []
        curriculum.append(_make_unit(i, title, concepts, prereqs))
    save_curriculum(subject, curriculum)
    return curriculum

def build_from_book(book_path: str, subject: str) -> list:
    path = Path(book_path)
    headings = []

    if path.suffix.lower() == ".pdf":
        headings = _extract_pdf_headings(path)
        if not headings:
            curriculum = [_make_unit(1, f"Book: {path.name}", ["book_content_to_be_read"], [], 1)]
            curriculum[0]["notes"] = f"Manual read required for {book_path}."
            save_curriculum(subject, curriculum)
            return curriculum
    else:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
            for line in text.splitlines():
                for pattern in HEADING_PATTERNS:
                    m = pattern.match(line.strip())
                    if m: headings.append(m.group(1) if m.lastindex else line.strip()); break
        except Exception:
            return build_from_topic(subject, f"Topic: {path.name}")

    if not headings: return build_from_topic(subject, f"Topic: {path.name}")

    chunk_size = 4
    chunks = [headings[i:i + chunk_size] for i in range(0, len(headings), chunk_size)]
    curriculum = []
    for i, chunk in enumerate(chunks, 1):
        unit_title = f"Unit {i}: {chunk[0]}"
        concepts = [h.lower().replace(" ", "_")[:40] for h in chunk]
        prereqs = [f"concept_{i-1}_1"] if i > 1 else []
        curriculum.append(_make_unit(i, unit_title, concepts, prereqs, len(chunk)))

    BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    (BOOKS_DIR / f"{_slug(subject)}_book.json").write_text(json.dumps({"title": path.stem, "units": curriculum}, indent=2), encoding="utf-8")
    save_curriculum(subject, curriculum)
    return curriculum

def save_curriculum(subject: str, curriculum: list) -> None:
    data = load_subject(subject)
    data["curriculum"] = curriculum
    save_subject(subject, data)

def get_current_unit(subject: str) -> dict | None:
    data = load_subject(subject)
    for unit in data.get("curriculum", []):
        if not unit.get("completed"): return unit
    return None

def mark_unit_complete(subject: str, unit_number: int) -> None:
    data = load_subject(subject)
    for unit in data.get("curriculum", []):
        if unit["unit"] == unit_number: unit["completed"] = True; break
    save_subject(subject, data)

def get_all_concepts_flat(subject: str) -> list:
    data = load_subject(subject)
    return [c for u in data.get("curriculum", []) for c in u.get("concepts", [])]

def curriculum_exists(subject: str) -> bool:
    return bool(load_subject(subject).get("curriculum"))
