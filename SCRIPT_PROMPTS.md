# Teacher Skill — 13 Script Build Prompts

Each prompt below is self-contained. Paste it directly into Gemini CLI (or any AI)
and it will build exactly the right script. Scripts are designed to work together
as a system — read the "Connects to" section of each prompt before building so you
understand the data contracts between files.

All scripts live in: `~/.gemini/skills/teacher/scripts/`
All data lives in: `~/.gemini/teacher/`

---

## PROMPT 01 — `memory/memory.py`

Build first. Everything else depends on it.

```
Build a Python module at ~/.gemini/skills/teacher/scripts/memory/memory.py

This is the central memory layer for a Gemini CLI teacher skill. It manages
reading and writing all persistent JSON data stored in ~/.gemini/teacher/.

DIRECTORY STRUCTURE it must create if missing:
~/.gemini/teacher/
├── profile.json
├── spaced_repetition.json
├── sessions/
├── subjects/
└── books/

DATA SCHEMAS:

profile.json:
{
  "name": str,
  "preferred_language": "en" | "fr" | "both",
  "learning_style": str,          // e.g. "example-first", "theory-first"
  "pace": "slow" | "normal" | "fast",
  "first_session": ISO date string,
  "total_sessions": int,
  "subjects_studied": [str]
}

subjects/<subject_name>.json:
{
  "subject": str,
  "created": ISO date string,
  "last_studied": ISO date string,
  "curriculum": [...],            // set by curriculum_builder
  "concepts": {
    "<concept_name>": {
      "status": "unknown" | "familiar" | "understood" | "mastered",
      "mastery_score": float 0.0-1.0,
      "attempts": int,
      "correct": int,
      "last_seen": ISO date string,
      "last_score": float,
      "weak": bool,
      "avoided": bool,
      "notes": str
    }
  }
}

spaced_repetition.json:
{
  "queue": [
    {
      "subject": str,
      "concept": str,
      "due_date": ISO date string,
      "interval_days": int,
      "ease_factor": float,       // SM-2 ease factor, starts at 2.5
      "repetitions": int
    }
  ]
}

FUNCTIONS to implement:

def ensure_dirs() -> None
  Creates ~/.gemini/teacher/ and all subdirectories if they don't exist.

def load_profile() -> dict
  Reads profile.json. Returns empty default dict if file doesn't exist.

def save_profile(profile: dict) -> None
  Writes profile.json with indent=2.

def load_subject(subject: str) -> dict
  Reads subjects/<subject>.json. Returns empty default dict if not found.
  Normalizes subject name to lowercase, hyphens replace spaces.

def save_subject(subject: str, data: dict) -> None
  Writes subjects/<subject>.json with indent=2.

def load_sr_queue() -> dict
  Reads spaced_repetition.json. Returns {"queue": []} if not found.

def save_sr_queue(data: dict) -> None
  Writes spaced_repetition.json with indent=2.

def list_subjects() -> list[str]
  Returns list of all subject names from subjects/ directory.

def subject_exists(subject: str) -> bool
  Returns True if subjects/<subject>.json exists.

def get_concept(subject: str, concept: str) -> dict | None
  Returns concept dict from subject data or None if not found.

def update_concept(subject: str, concept: str, updates: dict) -> None
  Loads subject, merges updates into concept dict, saves subject.
  Creates concept entry with defaults if it doesn't exist.

REQUIREMENTS:
- Use pathlib.Path throughout, never os.path
- All file reads/writes use UTF-8 encoding
- All date strings use datetime.now().isoformat()
- Handle JSON decode errors gracefully — log warning, return default
- No external dependencies beyond Python stdlib
- Module is importable: all logic inside functions, no top-level side effects
- Add a __main__ block that runs ensure_dirs() and prints "Memory initialized."
```

---

## PROMPT 02 — `memory/session_manager.py`

Build after memory.py.

```
Build a Python module at ~/.gemini/skills/teacher/scripts/memory/session_manager.py

This manages individual teaching session logs for a Gemini CLI teacher skill.
A session is one continuous teaching interaction — it has a start, an end, and
a full record of what happened in between.

IMPORTS:
from memory.memory import ensure_dirs, load_subject, save_subject
Uses pathlib.Path, json, datetime, uuid from stdlib only.

SESSION FILE LOCATION:
~/.gemini/teacher/sessions/<subject>_<YYYY-MM-DD>_<short_uuid>.json

SESSION SCHEMA:
{
  "session_id": str,           // uuid4 short (first 8 chars)
  "subject": str,
  "date": ISO date string,
  "mode": "full" | "parenthesis" | "warmup-only",
  "duration_minutes": int,     // calculated at close
  "concepts_covered": [str],
  "questions_asked": int,
  "correct_answers": int,
  "wrong_answers": int,
  "avoided_answers": int,      // user said "skip" or "I don't know" without trying
  "feynman_done": bool,
  "warmup_done": bool,
  "events": [                  // full chronological log
    {
      "type": "question" | "answer" | "explanation" | "feynman" |
              "warmup" | "shortcut_attempt" | "pushback" | "concept_mastered",
      "timestamp": ISO string,
      "concept": str,
      "content": str,
      "score": float | null     // 0.0-1.0 if scoreable
    }
  ],
  "opened_at": ISO string,
  "closed_at": ISO string | null,
  "summary": str | null        // filled at close by session_report
}

FUNCTIONS to implement:

def open_session(subject: str, mode: str = "full") -> dict
  Creates a new session dict with opened_at = now, generates session_id.
  Does NOT save to disk yet — returns the dict for the caller to hold in memory.

def log_event(session: dict, event_type: str, concept: str, content: str,
              score: float | None = None) -> dict
  Appends an event to session["events"]. Updates counters:
  - questions_asked++ if type == "question"
  - correct_answers++ if type == "answer" and score >= 0.7
  - wrong_answers++ if type == "answer" and score < 0.7
  - avoided_answers++ if type == "shortcut_attempt"
  Returns updated session dict.

def close_session(session: dict, summary: str = "") -> dict
  Sets closed_at = now, calculates duration_minutes from opened_at.
  Sets summary field. Saves session to disk.
  Also updates the subject's last_studied field via save_subject.
  Returns final session dict.

def load_session(session_id: str) -> dict | None
  Searches ~/.gemini/teacher/sessions/ for a file containing session_id.
  Returns parsed dict or None if not found.

def list_sessions(subject: str | None = None) -> list[dict]
  Returns list of all session dicts, optionally filtered by subject.
  Sorted by date descending (newest first).
  Loads all session files from sessions/ directory.

def get_last_session(subject: str) -> dict | None
  Returns the most recent session for a subject, or None.

REQUIREMENTS:
- No external dependencies
- Robust file handling — if a session file is corrupt, skip it in list_sessions
- Duration calculation should handle sessions that crash (closed_at is None)
  by returning -1 for duration in that case
- session_id is uuid4().hex[:8]
```

---

## PROMPT 03 — `memory/parenthesis.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/memory/parenthesis.py

This handles "parenthesis mode" for a Gemini CLI teacher skill. Parenthesis mode
is when the user is in the middle of a working task and opens a teaching bracket
to learn a concept quickly, then closes it and returns to exactly where they were.

CONCEPT:
Think of it like a function call stack. The user's work context is the caller.
The teaching session is the called function. When the lesson ends, we return
to the caller's context cleanly.

PARENTHESIS STATE FILE:
~/.gemini/teacher/parenthesis_state.json

STATE SCHEMA:
{
  "active": bool,
  "opened_at": ISO string | null,
  "pre_lesson_context": {
    "description": str,           // what the user was doing: "building Vendix POS module"
    "files_in_focus": [str],      // file paths the user mentioned
    "task_summary": str,          // brief of the task
    "last_user_message": str      // the message just before the lesson opened
  } | null,
  "lesson_concept": str | null,   // what triggered the parenthesis
  "lesson_subject": str | null,
  "session_id": str | null        // links to session_manager session
}

FUNCTIONS to implement:

def open_parenthesis(context_description: str, task_summary: str,
                     last_message: str, concept: str, subject: str,
                     files_in_focus: list[str] | None = None) -> dict
  Creates and saves parenthesis state with active=True.
  Returns the state dict.

def close_parenthesis() -> dict | None
  Loads current state. Sets active=False. Saves.
  Returns the pre_lesson_context so the CLI can restore it.
  Returns None if no active parenthesis.

def get_state() -> dict
  Reads parenthesis_state.json. Returns default inactive state if not found.

def is_active() -> bool
  Returns True if a parenthesis is currently open.

def get_return_context() -> dict | None
  Returns pre_lesson_context if active, None otherwise.
  This is what Gemini CLI reads to know what to say when closing the bracket:
  "We were working on X. Back to it."

REQUIREMENTS:
- Atomic writes — write to temp file then rename to avoid corruption
- No external dependencies
- The state file is always valid JSON even if the process crashes
  (use try/except on load, return default if corrupt)
```

---

## PROMPT 04 — `learning/mastery_model.py`

Core intelligence. Build carefully.

```
Build a Python module at ~/.gemini/skills/teacher/scripts/learning/mastery_model.py

This is the mastery scoring engine for a Gemini CLI teacher skill. It defines
what "mastery" means, calculates mastery scores from evidence, and determines
when a concept moves between levels.

MASTERY LEVELS (ordered):
  0 = "unknown"      — never seen
  1 = "familiar"     — seen it, can recognize
  2 = "understood"   — can explain it
  3 = "mastered"     — can use it, teach it, apply it under pressure

MASTERY SCORE: float 0.0 to 1.0
  - 0.0–0.25  → unknown
  - 0.26–0.50 → familiar
  - 0.51–0.80 → understood
  - 0.81–1.00 → mastered

FORGETTING CURVE:
  Score decays over time if concept is not reviewed.
  Decay formula: score * (0.9 ** days_since_seen)
  Applied when calculating current score, not stored.

SCORING INPUTS (all optional, combine additively):
  correctness_score: float 0.0-1.0   — was the answer right? (weight: 0.40)
  explanation_score: float 0.0-1.0   — feynman check quality (weight: 0.35)
  speed_score: float 0.0-1.0         — answered without long hesitation (weight: 0.10)
  confidence_score: float 0.0-1.0    — self-rated confidence matched outcome (weight: 0.15)

  If a component is not provided (None), redistribute its weight equally
  among provided components.

FUNCTIONS to implement:

def calculate_score(correctness: float | None = None,
                    explanation: float | None = None,
                    speed: float | None = None,
                    confidence: float | None = None) -> float
  Computes weighted composite score from available inputs.
  Returns float 0.0-1.0, rounded to 3 decimal places.

def score_to_level(score: float) -> str
  Returns mastery level string from score.

def level_to_int(level: str) -> int
  Returns 0-3 integer for a level string.

def apply_decay(score: float, last_seen_iso: str) -> float
  Calculates days since last_seen_iso, applies decay formula.
  Returns decayed score, minimum 0.0.

def update_mastery(concept_data: dict, new_score: float) -> dict
  Takes existing concept dict from memory.py schema.
  Updates: mastery_score using exponential moving average (alpha=0.4):
    new_mastery = alpha * new_score + (1 - alpha) * old_mastery
  Updates: status, attempts, correct (if new_score >= 0.7), last_score, last_seen.
  Sets weak=True if mastery_score < 0.5 and attempts >= 2.
  Returns updated concept dict. Does NOT write to disk.

def is_mastered(concept_data: dict) -> bool
  Returns True if status == "mastered" and mastery_score >= 0.81.

def needs_review(concept_data: dict) -> bool
  Apply decay to current score. Return True if decayed score < 0.6.

def get_mastery_summary(subject_data: dict) -> dict
  Takes full subject dict from memory.py.
  Returns:
  {
    "total_concepts": int,
    "by_level": {"unknown": int, "familiar": int, "understood": int, "mastered": int},
    "weak_concepts": [str],
    "avoided_concepts": [str],
    "ready_for_next": bool    // True if >= 70% of concepts are understood or mastered
  }

REQUIREMENTS:
- Pure functions — no file I/O, no side effects
- No external dependencies
- All float arithmetic rounded to 3 decimal places
- Decay never makes score go below 0.0
- EMA never goes above 1.0
- Add docstring to every function explaining the formula used
```

---

## PROMPT 05 — `learning/scheduler.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/learning/scheduler.py

This is the spaced repetition scheduler for a Gemini CLI teacher skill.
It decides what concepts to review today and when to schedule next reviews.
Uses a simplified SM-2 algorithm.

IMPORTS:
from memory.memory import load_sr_queue, save_sr_queue, load_subject
Uses datetime, math from stdlib only.

SM-2 ALGORITHM (simplified):
  After each review, update the interval:
  - If score < 0.6 (failed): reset interval to 1 day, keep ease_factor
  - If score >= 0.6 (passed):
      if repetitions == 0: interval = 1
      elif repetitions == 1: interval = 6
      else: interval = round(prev_interval * ease_factor)
  
  ease_factor update:
    new_ef = ease_factor + (0.1 - (1-score) * (0.08 + (1-score) * 0.02))
    Clamp ease_factor to minimum 1.3

  repetitions: increment if score >= 0.6, reset to 0 if failed.

QUEUE ITEM SCHEMA (matches memory.py spaced_repetition.json):
{
  "subject": str,
  "concept": str,
  "due_date": ISO date string,
  "interval_days": int,
  "ease_factor": float,
  "repetitions": int
}

FUNCTIONS to implement:

def add_to_queue(subject: str, concept: str) -> None
  Adds a new concept to the SR queue with:
    due_date = today, interval_days=1, ease_factor=2.5, repetitions=0
  If concept already in queue, does nothing.

def remove_from_queue(subject: str, concept: str) -> None
  Removes concept from queue. No-op if not found.

def get_due_today(subject: str | None = None) -> list[dict]
  Returns all queue items where due_date <= today.
  Optionally filtered by subject.
  Sorted by due_date ascending (most overdue first).

def get_overdue(subject: str | None = None) -> list[dict]
  Returns items where due_date < today (strictly overdue, not just today).

def update_after_review(subject: str, concept: str, score: float) -> None
  Applies SM-2 update to the queue item.
  Recalculates interval, ease_factor, repetitions.
  Sets new due_date = today + new interval_days.
  If score >= 0.81 for 3+ consecutive repetitions, remove from queue entirely
  (concept is mastered, no longer needs scheduling).

def get_warmup_set(subject: str, count: int = 3) -> list[str]
  Returns up to `count` concept names due for review for the given subject.
  Priority: overdue > due today > weakest concepts not yet in queue.
  Returns just concept name strings, not full queue items.

def queue_stats(subject: str | None = None) -> dict
  Returns:
  {
    "total_queued": int,
    "due_today": int,
    "overdue": int,
    "next_due": ISO date string | null
  }

REQUIREMENTS:
- No external dependencies
- Date comparisons use datetime.date.today(), not datetime.datetime
- SM-2 ease_factor minimum hard-clamped at 1.3
- Duplicate detection in add_to_queue uses (subject, concept) as key
- All queue mutations go through load → modify → save cycle
```

---

## PROMPT 06 — `learning/progress_tracker.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/learning/progress_tracker.py

This tracks learning progress across sessions for a Gemini CLI teacher skill.
It sits between session_manager (raw events) and mastery_model (scoring) —
it processes what happened in a session and updates the subject's concept map.

IMPORTS:
from memory.memory import load_subject, save_subject, update_concept, load_sr_queue
from learning.mastery_model import update_mastery, needs_review, get_mastery_summary
from learning.scheduler import add_to_queue, update_after_review
Uses datetime from stdlib only.

FUNCTIONS to implement:

def record_attempt(subject: str, concept: str, score: float,
                   event_type: str = "answer") -> dict
  Core function. Called after every scored interaction.
  Steps:
    1. Load current concept data from subject file (or create default)
    2. Call update_mastery(concept_data, score) → updated concept
    3. Save updated concept via update_concept()
    4. Call update_after_review(subject, concept, score) for SR scheduler
    5. If score < 0.5 and not already in SR queue, call add_to_queue()
    6. Return updated concept dict

def mark_avoided(subject: str, concept: str) -> None
  User skipped or said "I don't know" without attempting.
  Sets concept["avoided"] = True, increments attempts.
  Adds to SR queue if not already there.
  Does NOT update mastery_score (no evidence either way).

def mark_concept_introduced(subject: str, concept: str) -> None
  First time a concept is seen in a session.
  If concept doesn't exist in subject, creates it with status="familiar".
  Adds to SR queue.

def get_weak_concepts(subject: str, limit: int = 5) -> list[str]
  Returns up to `limit` concept names where weak=True, sorted by mastery_score asc.

def get_avoided_concepts(subject: str) -> list[str]
  Returns all concept names where avoided=True.

def get_session_progress(subject: str, session_events: list[dict]) -> dict
  Takes the events list from a session dict.
  Calculates and returns:
  {
    "concepts_introduced": int,
    "concepts_improved": int,      // mastery_score went up
    "concepts_mastered": int,      // reached mastered status this session
    "average_score": float,
    "weakest_concept": str | null,
    "strongest_concept": str | null
  }

def should_move_on(subject: str, current_concept: str) -> bool
  Returns True if the user is ready to move past current_concept.
  Logic: mastery_score >= 0.7 AND at least 2 correct attempts.

def get_overall_progress(subject: str) -> dict
  Calls get_mastery_summary from mastery_model.
  Adds SR stats from scheduler.queue_stats().
  Returns combined progress dict:
  {
    "subject": str,
    "total_concepts": int,
    "by_level": dict,
    "weak_concepts": [str],
    "avoided_concepts": [str],
    "ready_for_next": bool,
    "sr_due_today": int,
    "sr_overdue": int
  }

REQUIREMENTS:
- No external dependencies beyond the internal imports listed
- record_attempt is the main write path — all other write functions are thin wrappers
- Never raises exceptions to caller — catch and log internally
- Thread-safe is not required (single-user CLI tool)
```

---

## PROMPT 07 — `learning/curriculum_builder.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/learning/curriculum_builder.py

This builds lesson curricula for a Gemini CLI teacher skill. It creates structured
learning paths either from scratch (topic-based) or from a provided book/document.

IMPORTS:
from memory.memory import load_subject, save_subject, subject_exists
Uses json, pathlib, datetime, re from stdlib only.

CURRICULUM SCHEMA (stored inside subject JSON as "curriculum" array):
[
  {
    "unit": int,               // 1-based index
    "title": str,
    "concepts": [str],         // ordered list of concept names
    "prerequisites": [str],    // concept names that must be understood first
    "estimated_sessions": int,
    "completed": bool,
    "notes": str
  }
]

BOOK INDEX SCHEMA (stored in ~/.gemini/teacher/books/<book_slug>.json):
{
  "title": str,
  "source_path": str,
  "indexed_at": ISO string,
  "units": [               // same schema as curriculum above
    { ... }
  ]
}

FUNCTIONS to implement:

def build_from_topic(subject: str, topic_description: str,
                     level: str = "beginner") -> list[dict]
  Builds a curriculum scaffold for a topic WITHOUT an AI call.
  This is a template generator — it produces a skeleton that Gemini CLI
  will then refine during the session.
  
  For level="beginner": 4-6 units, 3-5 concepts each, no prerequisites
  For level="intermediate": 5-8 units, 4-6 concepts each, units have prerequisites
  For level="advanced": 6-10 units, 5-8 concepts each, dense prerequisites
  
  Returns a list of unit dicts with placeholder titles like
  "Unit 1: Foundations", "Unit 2: Core Concepts" etc.
  Concepts are named ["concept_1_1", "concept_1_2"] as placeholders.
  
  NOTE: The actual concept names and titles are filled in by Gemini CLI
  when it starts the session. This is the structural scaffold only.

def build_from_book(book_path: str, subject: str) -> list[dict]
  Reads a text/markdown file at book_path.
  Extracts structure by scanning for:
    - Lines that look like chapter headings (# Heading, Chapter N:, PART N)
    - Numbered sections
    - Bold/uppercase topic names
  
  Groups headings into units of roughly 3-5 chapters each.
  Returns curriculum list with real titles from the book.
  
  Also saves a book index to ~/.gemini/teacher/books/<subject>_book.json.
  
  If file is a PDF path, just extract the filename and note that Gemini CLI
  should use its read_file tool to extract content — return a minimal
  skeleton with a note: "Book content to be read by Gemini CLI: <path>"

def save_curriculum(subject: str, curriculum: list[dict]) -> None
  Loads subject data, sets subject["curriculum"] = curriculum, saves.
  Creates subject file with defaults if it doesn't exist.

def get_current_unit(subject: str) -> dict | None
  Returns the first unit where completed=False, or None if all done.

def mark_unit_complete(subject: str, unit_number: int) -> None
  Sets curriculum[unit_number-1]["completed"] = True. Saves.

def get_all_concepts_flat(subject: str) -> list[str]
  Returns all concept names from all units as a flat list in order.

def curriculum_exists(subject: str) -> bool
  Returns True if subject has a non-empty curriculum array.

REQUIREMENTS:
- build_from_book must handle FileNotFoundError gracefully
- build_from_topic never makes network calls — pure local logic
- Curriculum is always saved to disk via save_curriculum, never returned without saving
- No external dependencies
```

---

## PROMPT 08 — `interaction/quiz_engine.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/interaction/quiz_engine.py

This generates question templates for a Gemini CLI teacher skill. It does NOT call
any AI API — it produces question SCAFFOLDS that Gemini CLI uses as a basis to
generate real questions during the session. Think of it as a question strategy
layer, not a question content layer. Gemini fills the content, this module
decides the structure and strategy.

QUESTION TYPES:
  "recall"        — "What is X?"
  "application"   — "How would you use X to solve Y?"
  "comparison"    — "What is the difference between X and Y?"
  "debugging"     — "What is wrong with this code/logic?"
  "prediction"    — "What will happen if...?"
  "design"        — "How would you design/build...?"
  "trap"          — Presents a subtly wrong statement, user must find the flaw

DIFFICULTY LEVELS: 1 (easiest) to 5 (hardest)

QUESTION SCAFFOLD SCHEMA:
{
  "type": str,
  "difficulty": int,
  "concept": str,
  "template": str,           // e.g. "What is {concept} and why does it matter?"
  "follow_up_template": str, // if answer is correct, go deeper
  "hint_template": str,      // used only after 2 failed attempts
  "expected_keywords": [str] // Gemini uses these to grade the answer
}

FUNCTIONS to implement:

def get_question_scaffold(concept: str, question_type: str,
                          difficulty: int = 2) -> dict
  Returns a scaffold dict for the given type and difficulty.
  Templates use {concept} as a placeholder that Gemini CLI fills.
  
  Implement at least 2 templates per question type (vary them).
  Example for type="recall", difficulty=1:
    template: "Can you explain what {concept} is in your own words?"
    follow_up: "Good. Now can you give me a real example of {concept}?"
    hint: "Think about what problem {concept} was designed to solve."

def get_progression(concept: str, mastery_score: float) -> list[dict]
  Returns an ordered list of 3-5 scaffolds for a concept,
  starting from the appropriate difficulty for the mastery_score:
    score < 0.3  → start at difficulty 1
    score < 0.6  → start at difficulty 2
    score < 0.8  → start at difficulty 3
    score >= 0.8 → start at difficulty 4
  
  Mix question types: start with recall, move to application/comparison,
  end with design or trap.

def get_trap_question(concept: str, common_mistakes: list[str] | None = None) -> dict
  Returns a trap scaffold. If common_mistakes provided, uses the first one
  as the basis for the wrong statement template.
  Template: "Here is a statement about {concept}: [WRONG STATEMENT].
             What is wrong with it?"

def get_feynman_scaffold(concept: str) -> dict
  Returns a scaffold for the Feynman check:
  {
    "prompt_template": "Explain {concept} to me as if I've never heard of it.",
    "follow_up_template": "You said [X]. Can you give a concrete example of that?",
    "scoring_hints": [
      "Did they use plain language?",
      "Did they give an example?",
      "Did they identify what problem it solves?",
      "Did they avoid just reciting a definition?"
    ]
  }

def get_confidence_prompt() -> str
  Returns the standard confidence rating prompt string:
  "How confident are you in that answer? Rate yourself 1-5.
   (1=guessing, 3=pretty sure, 5=absolutely certain)"

REQUIREMENTS:
- Pure data/logic module — no file I/O, no AI calls, no subprocess
- At least 2 template variants per question type to avoid repetition
- Templates always use {concept} as the only placeholder
- No external dependencies
```

---

## PROMPT 09 — `interaction/feynman.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/interaction/feynman.py

This manages the Feynman check interaction for a Gemini CLI teacher skill.
The Feynman technique: ask the user to explain a concept as if teaching someone
who knows nothing. Their explanation reveals gaps. Gaps become the next lesson.

IMPORTS:
from interaction.quiz_engine import get_feynman_scaffold
from learning.mastery_model import calculate_score
from learning.progress_tracker import record_attempt
Uses re, datetime from stdlib only.

FEYNMAN SESSION SCHEMA:
{
  "concept": str,
  "subject": str,
  "prompt_given": str,
  "user_explanation": str,
  "gaps_found": [str],         // concepts/aspects not covered or wrong
  "strengths_found": [str],    // what they got right
  "score": float,
  "verdict": "strong" | "partial" | "weak",
  "follow_up_questions": [str]  // specific questions targeting gaps
}

FUNCTIONS to implement:

def start_feynman(concept: str, subject: str) -> dict
  Returns a feynman session dict (not saved yet) with the prompt populated
  from quiz_engine.get_feynman_scaffold(concept).
  Returns just the initial state — caller (Gemini CLI) gives prompt to user.

def evaluate_explanation(feynman_session: dict,
                         user_explanation: str,
                         concept_keywords: list[str]) -> dict
  Core evaluation function.
  
  Takes the user's explanation text and a list of expected keywords/concepts.
  
  Scoring logic (no AI call — pure text analysis):
    length_score: 
      < 20 words → 0.1
      20-50 words → 0.5
      50+ words → 1.0
    
    keyword_coverage:
      count how many concept_keywords appear in explanation (case-insensitive)
      score = found / total keywords (or 1.0 if no keywords provided)
    
    example_present:
      1.0 if explanation contains words like "example", "for instance",
      "like when", "imagine", "suppose", "e.g" — else 0.0
    
    jargon_ratio:
      Penalty if explanation is >60% technical terms with no plain language.
      Heuristic: count words >8 chars / total words. If >0.4, score = 0.6
      else score = 1.0
    
    Final score = calculate_score(
      correctness=keyword_coverage,
      explanation=length_score * example_present,
      speed=None,
      confidence=None
    )
  
  Sets gaps_found = keywords not found in explanation.
  Sets strengths_found = keywords found in explanation.
  Sets verdict: score>=0.7 → "strong", score>=0.4 → "partial", else "weak".
  Generates follow_up_questions from gaps (template: "You didn't mention X.
  Can you explain how {gap} relates to {concept}?")
  
  Returns updated feynman_session dict.

def save_feynman_result(feynman_session: dict, subject: str) -> None
  Calls record_attempt(subject, concept, score, event_type="feynman")
  Also saves feynman session to:
  ~/.gemini/teacher/sessions/feynman_<concept>_<date>.json

def get_gap_questions(feynman_session: dict) -> list[str]
  Returns the follow_up_questions list from a completed feynman session.
  These become the next questions in the teaching loop.

REQUIREMENTS:
- evaluate_explanation is a pure function except for the record_attempt side effect
  which is done in save_feynman_result, not in evaluate_explanation
- No AI API calls anywhere in this module
- All scoring is deterministic given the same inputs
- No external dependencies
```

---

## PROMPT 10 — `interaction/warmup.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/interaction/warmup.py

This manages the session warmup ritual for a Gemini CLI teacher skill.
Every session begins with 2-3 review questions from previous material before
touching anything new. No exceptions. This module decides what those questions
are and tracks whether the warmup was completed.

IMPORTS:
from learning.scheduler import get_warmup_set, update_after_review
from interaction.quiz_engine import get_question_scaffold, get_progression
from memory.memory import load_subject
from learning.mastery_model import apply_decay
Uses datetime from stdlib only.

WARMUP SESSION SCHEMA:
{
  "subject": str,
  "date": ISO string,
  "concepts_selected": [str],
  "questions_given": int,
  "correct": int,
  "skipped": int,
  "completed": bool,
  "forced_skip": bool      // True if user skipped warmup (logged but allowed with warning)
}

FUNCTIONS to implement:

def build_warmup(subject: str, count: int = 3) -> dict
  Creates a warmup session dict.
  Gets concepts via scheduler.get_warmup_set(subject, count).
  
  If fewer than 3 concepts are due, fills remainder with concepts that have
  the lowest mastery_score from the subject file (even if not due).
  
  If subject has fewer than 3 concepts total, uses whatever exists.
  Returns warmup dict with concepts_selected filled.

def get_warmup_questions(warmup: dict) -> list[dict]
  For each concept in concepts_selected, calls quiz_engine.get_progression()
  with the concept's current mastery_score and picks the FIRST scaffold only.
  Returns list of question scaffolds — one per concept.

def record_warmup_answer(warmup: dict, concept: str, score: float) -> dict
  Updates warmup counters (correct if score >= 0.7).
  Calls update_after_review(subject, concept, score) for scheduler.
  Returns updated warmup dict.

def skip_warmup(warmup: dict) -> dict
  Sets forced_skip=True, completed=True.
  Returns updated dict with a warning message attached:
  warmup["skip_warning"] = "Warmup skipped. Concepts are added back to review queue."
  Adds all skipped concepts back to SR queue with due_date=today.

def complete_warmup(warmup: dict) -> dict
  Sets completed=True. Returns updated dict.

def warmup_required(subject: str) -> bool
  Returns True if subject has any concepts due for review today.
  Also returns True if this is not the first session for the subject
  (warmup is always required from session 2 onwards).

def get_warmup_summary(warmup: dict) -> str
  Returns a one-line summary string:
  "Warmup: {correct}/{total} correct. Reviewed: {concepts}."

REQUIREMENTS:
- build_warmup never returns an empty concepts_selected if subject has any concepts
- warmup_required returns False only if subject was just created (zero prior sessions)
- No external dependencies beyond internal imports
- skip_warmup does not prevent session from proceeding — it just logs and warns
```

---

## PROMPT 11 — `core/socratic_engine.py`

The most important script. Build with care.

```
Build a Python module at ~/.gemini/skills/teacher/scripts/core/socratic_engine.py

This is the behavioral core of a Gemini CLI teacher skill. It does NOT generate
content or make AI calls. It manages the state machine of a Socratic teaching
interaction — tracking where we are in the question-answer loop, detecting
shortcuts, enforcing the hard pushback rule, and deciding what action to take next.

IMPORTS:
from memory.session_manager import log_event
from learning.progress_tracker import record_attempt, mark_avoided, should_move_on
from learning.mastery_model import score_to_level
from interaction.quiz_engine import get_question_scaffold, get_progression
Uses datetime from stdlib only.

THE HARD RULE (enforce absolutely):
  The user never gets an explanation before they attempt an answer.
  If they ask for the answer directly, push back.
  If they fail 3 times on the same concept, CHANGE APPROACH — do not give the answer.
  The only way to get an explanation is to have attempted.

SHORTCUT PATTERNS to detect (check user input strings against these):
  Direct answer requests:
    "just tell me", "give me the answer", "what's the answer",
    "tell me how", "just show me", "skip this", "I don't want to"
  
  Fake attempt patterns (pretending to try):
    input is < 5 words AND contains "?", "idk", "dunno", "no idea",
    "i don't know", "not sure", "maybe", "probably"
  
  Frustration signals (handle with empathy, not surrender):
    "this is hard", "I give up", "I can't", "I don't understand",
    "this makes no sense", "forget it"

INTERACTION STATE SCHEMA:
{
  "subject": str,
  "concept": str,
  "phase": "questioning" | "awaiting_answer" | "evaluating" |
            "explaining" | "moving_on" | "blocked",
  "attempt_count": int,
  "consecutive_failures": int,
  "last_question_scaffold": dict | null,
  "approach_used": str,           // "socratic" | "analogy" | "example-first" | "breakdown"
  "shortcut_attempts": int,
  "frustration_signals": int,
  "ready_to_advance": bool
}

FUNCTIONS to implement:

def new_interaction(subject: str, concept: str) -> dict
  Returns a fresh interaction state dict for a concept.

def detect_shortcut(user_input: str) -> str | None
  Checks user input against shortcut patterns.
  Returns pattern category ("direct_request" | "fake_attempt" | "frustration")
  or None if no shortcut detected.

def get_pushback_response(shortcut_type: str, attempt_count: int,
                          concept: str) -> str
  Returns the exact pushback message Gemini CLI should deliver.
  
  For "direct_request":
    attempt 1: "You're asking me to give you the answer. I won't.
                What do you already know about {concept}? Start there."
    attempt 2+: "Still not going to give it to you. Break it down smaller.
                 What is ONE thing you know that's related to {concept}?"
  
  For "fake_attempt":
    "That's not an attempt, that's a pass. Try something — even if it's wrong.
     Wrong answers teach more than silence."
  
  For "frustration":
    "I hear you — this is hard. That's the point. Let's approach it differently.
     Forget the big picture for a second. What is the smallest piece of
     {concept} that you DO understand?"

def evaluate_attempt(user_answer: str, expected_keywords: list[str],
                     concept: str) -> dict
  Scores the user's answer without AI.
  
  Scoring:
    keyword_hits = count of expected_keywords found in user_answer (case-insensitive)
    coverage = keyword_hits / len(expected_keywords) if expected_keywords else 0.5
    length_bonus = 0.1 if len(user_answer.split()) > 15 else 0.0
    score = min(1.0, coverage + length_bonus)
  
  Returns:
  {
    "score": float,
    "keywords_found": [str],
    "keywords_missing": [str],
    "verdict": "correct" | "partial" | "wrong",
    "next_action": "advance" | "follow_up" | "change_approach" | "explain_now"
  }
  
  next_action logic:
    score >= 0.7 → "advance"
    score >= 0.4 → "follow_up"
    consecutive_failures >= 3 → "change_approach"
    score < 0.4 and consecutive_failures < 3 → "follow_up"
    consecutive_failures >= 5 → "explain_now" (last resort, log it)

def advance_interaction(state: dict, score: float,
                        session: dict, subject: str) -> dict
  Called when user answers correctly (score >= 0.7).
  Updates state: ready_to_advance = should_move_on(subject, concept)
  Logs event via session_manager.log_event()
  Calls record_attempt(subject, concept, score)
  Returns updated state.

def change_approach(state: dict) -> dict
  Called after 3 consecutive failures.
  Cycles through approaches: socratic → analogy → example-first → breakdown
  Resets consecutive_failures to 0.
  Returns updated state with new approach_used.

def get_approach_instruction(approach: str, concept: str) -> str
  Returns a directive for Gemini CLI telling it HOW to teach next:
  
  "analogy": "Switch to analogy mode. Find something from the user's known
               context and draw a parallel to {concept}. Do not explain
               {concept} directly — explain the analogy first."
  
  "example-first": "Give a concrete real-world example of {concept} in action
                    BEFORE asking any question. Then ask: 'What pattern do you
                    notice in that example?'"
  
  "breakdown": "Decompose {concept} into its smallest possible parts.
                Ask about only the first part. Ignore the rest for now."
  
  "socratic": "Return to Socratic questioning. Ask a leading question that
               makes the user discover the answer themselves."

def is_blocked(state: dict) -> bool
  Returns True if shortcut_attempts >= 3 in one concept session.
  Blocked means Gemini CLI should deliver a final firm message and move on:
  "We're going in circles. I'm marking this concept for intensive review.
   We'll come back to it. Moving on."

REQUIREMENTS:
- This module is a state machine manager — it never prints or writes to disk directly
- All disk writes go through session_manager and progress_tracker
- Pushback messages are final strings ready for Gemini CLI to deliver verbatim
- No external dependencies beyond internal imports
- get_pushback_response and get_approach_instruction return strings,
  not dicts — Gemini CLI uses them directly as instructions/responses
```

---

## PROMPT 12 — `content/content_engine.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/content/content_engine.py

This is the content scaffolding engine for a Gemini CLI teacher skill. It does NOT
generate actual teaching content — that is Gemini CLI's job. This module produces
structured BRIEFS that tell Gemini CLI exactly what kind of content to generate,
with what constraints, for what purpose. Think of it as a content director,
not a content creator.

IMPORTS:
from memory.memory import load_subject, load_profile
from learning.mastery_model import score_to_level, get_mastery_summary
from learning.progress_tracker import get_weak_concepts
Uses json, pathlib from stdlib only.

CONTENT BRIEF SCHEMA:
{
  "type": "explanation" | "example" | "analogy" | "mini_lesson" |
          "challenge" | "summary" | "wrong_example",
  "concept": str,
  "subject": str,
  "target_level": str,          // mastery level to teach toward
  "user_current_level": str,    // current mastery level
  "constraints": [str],         // rules Gemini must follow when generating
  "context_hints": [str],       // hints about the user's background/projects
  "length": "short" | "medium" | "long",
  "language": "en" | "fr",
  "avoid": [str]                // things Gemini must NOT include
}

FUNCTIONS to implement:

def build_explanation_brief(subject: str, concept: str) -> dict
  Builds a brief for explaining a concept.
  Loads subject data to get current mastery level.
  Loads profile to get preferred language and learning_style.
  
  Constraints based on level:
    unknown/familiar: ["use plain language", "no jargon without definition",
                       "start with why it matters, not what it is"]
    understood: ["use precise terminology", "connect to adjacent concepts"]
    mastered: ["challenge assumptions", "discuss edge cases and tradeoffs"]
  
  context_hints: pulled from profile["learning_style"] and
                 any project context in profile (e.g. "user builds POS apps")

def build_analogy_brief(subject: str, concept: str,
                        user_background: str | None = None) -> dict
  Builds a brief requesting an analogy.
  If user_background provided, adds it to context_hints.
  Constraints: ["analogy must come before explanation",
                "use something from the user's background if possible",
                "make the mapping explicit: X is like Y because Z"]

def build_example_brief(subject: str, concept: str,
                        difficulty: int = 2) -> dict
  Builds a brief for a code/real-world example.
  difficulty 1-2: simple, one concept at a time
  difficulty 3-4: realistic, multiple concepts interacting
  difficulty 5: production-level, real tradeoffs visible
  
  For coding subjects, constraints include:
    ["use runnable code if possible", "add comments explaining each step",
     "show expected output"]

def build_wrong_example_brief(subject: str, concept: str) -> dict
  Builds a brief for a deliberate wrong/buggy example.
  Constraints: ["introduce exactly ONE subtle mistake",
                "the mistake must be related to a common misconception",
                "do not point out the mistake explicitly",
                "end with: 'What is wrong here?'"]

def build_mini_lesson_brief(subject: str, concept: str) -> dict
  Builds a brief for a short focused lesson (3-5 minutes of content).
  Structure constraints:
    ["start with one question to prime thinking",
     "explain in 2-3 short paragraphs maximum",
     "include one example",
     "end with one question to check understanding",
     "do not summarize — end on a question, not a conclusion"]

def get_session_brief(subject: str) -> dict
  Builds an overall brief for starting a new session.
  Includes:
    - current unit from curriculum
    - concepts to cover today (from scheduler due list + next unit concepts)
    - warm_up_required: bool
    - suggested_duration_minutes: int (based on concepts count * 8 min each)
    - language: from profile
    - user_level_summary: from get_mastery_summary

def build_challenge_brief(subject: str, concept: str) -> dict
  Builds a brief for an advanced challenge problem.
  Constraints: ["do not provide hints unless explicitly asked",
                "problem should require combining at least 2 concepts",
                "real-world scenario, not abstract"]

REQUIREMENTS:
- All briefs are dicts — never strings
- Gemini CLI reads the brief and generates content accordingly
- context_hints should always include project context from profile if available
- No external dependencies beyond internal imports
- No AI calls — pure data assembly
```

---

## PROMPT 13 — `reporting/session_report.py`

```
Build a Python module at ~/.gemini/skills/teacher/scripts/reporting/session_report.py

This generates end-of-session reports for a Gemini CLI teacher skill.
Reports are brutally honest. They tell the user what they actually know,
what they think they know but don't, and what they avoided. No sugarcoating.
Reports are saved as both JSON (for memory) and readable Markdown (for the user).

IMPORTS:
from memory.memory import load_subject, load_profile
from memory.session_manager import load_session, close_session
from learning.mastery_model import get_mastery_summary, apply_decay
from learning.progress_tracker import get_weak_concepts, get_avoided_concepts,
                                       get_session_progress
from learning.scheduler import queue_stats
Uses pathlib, datetime, json from stdlib only.

REPORT OUTPUT LOCATION:
Markdown: ~/teacher-sessions/<subject>_<date>.md
JSON summary: stored inside session JSON via close_session()

REPORT SCHEMA:
{
  "session_id": str,
  "subject": str,
  "date": ISO string,
  "duration_minutes": int,
  "what_you_know": [str],         // mastered concepts
  "what_you_think_you_know": [    // understood but weak evidence
    {"concept": str, "reason": str}
  ],
  "what_you_dont_know": [str],    // unknown/familiar with low scores
  "what_you_avoided": [str],      // avoided concepts
  "session_highlights": {
    "best_concept": str | null,
    "hardest_concept": str | null,
    "questions_asked": int,
    "accuracy_rate": float,
    "feynman_done": bool,
    "warmup_done": bool,
    "shortcut_attempts": int
  },
  "next_session_focus": [str],    // top 3 concepts to prioritize next time
  "honest_verdict": str,          // one paragraph, no softening
  "review_due_count": int
}

FUNCTIONS to implement:

def generate_report(session: dict, subject: str) -> dict
  Builds the full report dict from session data and subject memory.
  
  what_you_know: concepts with mastery_score >= 0.81
  what_you_think_you_know: concepts with status="understood" but
    mastery_score < 0.65 OR avoided=True at least once
  what_you_dont_know: concepts with mastery_score < 0.5
  what_you_avoided: get_avoided_concepts(subject)
  
  honest_verdict logic:
    accuracy = session correct_answers / questions_asked (or 0 if none)
    shortcut_ratio = shortcut_attempts / questions_asked (or 0)
    
    if accuracy >= 0.8 and shortcut_ratio == 0:
      verdict = "Strong session. You engaged honestly and it shows."
    elif accuracy >= 0.6 and shortcut_ratio < 0.2:
      verdict = "Decent session. Some gaps remain — see weak concepts above."
    elif shortcut_ratio >= 0.3:
      verdict = "You tried to shortcut {shortcut_attempts} times. The concepts
                 you avoided are still waiting. They won't disappear."
    elif accuracy < 0.4:
      verdict = "Hard session. That's fine — struggle is learning.
                 Focus on {hardest_concept} before next session."
    else:
      verdict = "Mixed session. Progress was made but consistency is missing."
  
  next_session_focus: top 3 from weak_concepts + avoided_concepts combined,
    prioritized by (avoided first, then lowest mastery_score)

def render_markdown(report: dict) -> str
  Renders the report dict as a clean readable Markdown string.
  
  Structure:
  # Session Report — {subject} — {date}
  **Duration:** {duration} min | **Accuracy:** {accuracy}%
  
  ## ✅ What You Actually Know
  (list what_you_know or "Nothing mastered yet — keep going.")
  
  ## ⚠️ What You Think You Know (but evidence is thin)
  (list with reason for each)
  
  ## ❌ What You Don't Know Yet
  (list what_you_dont_know)
  
  ## 👻 What You Avoided
  (list what_you_avoided or "Nothing avoided — good.")
  
  ## Next Session Priority
  (numbered list of next_session_focus)
  
  ## Honest Verdict
  {honest_verdict}
  
  ---
  *{review_due_count} concepts due for review. Run warmup at next session start.*

def save_report(report: dict, session: dict, subject: str) -> str
  Saves JSON summary by calling close_session(session, summary=honest_verdict).
  Renders and saves Markdown to ~/teacher-sessions/<subject>_<YYYY-MM-DD>.md
  Creates ~/teacher-sessions/ if it doesn't exist.
  Returns the Markdown file path as a string.

def get_cumulative_report(subject: str) -> dict
  Reads all session files for a subject from ~/.gemini/teacher/sessions/
  Aggregates:
  {
    "subject": str,
    "total_sessions": int,
    "total_duration_minutes": int,
    "total_questions": int,
    "overall_accuracy": float,
    "total_shortcut_attempts": int,
    "concepts_mastered": [str],
    "concepts_still_weak": [str],
    "first_session": ISO date,
    "last_session": ISO date
  }

REQUIREMENTS:
- render_markdown produces valid Markdown, no raw JSON exposed to user
- honest_verdict is never empty and never vague — always names specifics
- save_report always creates the ~/teacher-sessions/ directory if missing
- No external dependencies beyond internal imports
- Markdown file is UTF-8, LF line endings
```

---

## HOW TO BUILD IN ORDER

Paste these prompts in this exact sequence to avoid import errors:

```
1.  memory/memory.py
2.  memory/session_manager.py
3.  memory/parenthesis.py
4.  learning/mastery_model.py
5.  learning/scheduler.py
6.  learning/progress_tracker.py
7.  learning/curriculum_builder.py
8.  interaction/quiz_engine.py
9.  interaction/feynman.py
10. interaction/warmup.py
11. core/socratic_engine.py
12. content/content_engine.py
13. reporting/session_report.py
```

After all 13 scripts are built, build SKILL.md last —
it references all scripts by name and path.
