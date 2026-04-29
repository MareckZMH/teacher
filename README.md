<div align="center">

# 🎓 Teacher Skill

**A strict, Socratic AI teacher that works across all major AI coding agents.**
*Forces you to think. Refuses to give you answers. Makes you actually learn.*

![Version](https://img.shields.io/badge/version-1.1.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![License](https://img.shields.io/badge/license-MIT-brightgreen)
![Agents](https://img.shields.io/badge/agents-Gemini_CLI_%7C_Claude_Code_%7C_Copilot_%7C_Cursor-orange)

</div>

---

## What Is This?

AI answer machines make you dependent. This skill makes you capable. It is a teaching skill that works inside your AI agent — it intercepts learning moments and turns them into Socratic sessions instead of answers.

## Why It Exists

Struggle is the mechanism of learning. The harder it feels, the more it's working. This skill is built on that belief.

## Features

| Feature | Description |
|---------|-------------|
| 🧠 Socratic Loop | Never answers before you attempt |
| 🔁 Spaced Repetition | SM-2 algorithm, reviews what you forget |
| 📊 Mastery Tracking | 4-level scoring with forgetting curve decay |
| 📖 Book Integration | Drop a PDF/text, builds a curriculum from it |
| 🔬 Feynman Check | Explain it back or the session doesn't end |
| 📝 Honest Reports | Brutal end-of-session summary saved to ~/teacher-sessions/ |
| 🔀 Parenthesis Mode | Learn a concept mid-task, then return to work |
| 🌍 Bilingual | English + French, auto-detects language |
| 📈 Adaptive Difficulty | Escalates when you're on a streak |
| 👤 Personalized | Remembers name, projects, learning style |
| 💥 Crash Recovery | Auto-recovers broken sessions |
| 🧑‍💻 Expert Detection | Detects experts and escalates immediately |
| 📚 Full Course Engine | Commit to a learning timeline, tracked weekly |
| 📝 Homework Engine | Generates, verifies, enforces homework |
| 📋 Exam Engine | Unit and full-subject exams, inline or file |
| 📥 Dual Submission | Drop a file or paste inline — both work |
| 🎭 Personality Engine | Humorous / Strict / Adaptive teacher modes |
| 🧬 Learning DNA | Deep profile of how YOU specifically learn |
| 🕸️ Concept Graph | Visual dependency map exported as HTML |
| ⚠️ Mistake Patterns | Tracks and names your recurring errors |
| 🏆 HTML Portfolio | Full learning portfolio with charts and graph |
| 🔥 Accountability | Streak tracking, absence detection, reminders |
| 📊 Peer Comparison | Benchmarked against learning science data |
| 🗣️ Debate Mode | Agent defends a position — you argue against it |
| 🍅 Pomodoro | Built-in 25/5 timer integrated into sessions |
| 👥 Multi-User | Multiple profiles on one machine |
| 🔌 Plugin Platform | Install plugins from GitHub, extend the skill |
| 🔄 Self-Update | Update without reinstalling, data never touched |
| 🌐 Online Research | Builds curricula from top learning platforms |
| ⚡ Energy Check | Adapts session intensity to your energy level |

## How It Works (The Teaching Loop)

```text
  You ask a question
        ↓
  Teacher detects learning intent
        ↓
  Asks YOU a question first
        ↓
  You attempt an answer
        ↓
  Shortcut detected? → Hard pushback → Try again
  Wrong answer?      → Redirect, smaller question
  Partial answer?    → Follow-up on the gap
  Correct answer?    → Advance + go deeper
        ↓
  3 failures → Switch approach (analogy/example/breakdown)
  5 failures → Explain → Feynman check required
        ↓
  Concept mastered → Next concept
        ↓
  Session ends → Honest report saved
```

## Installation

### Gemini CLI
```bash
gemini skills install https://github.com/MareckZMH/teacher.git
```

### Universal (any agent)
```bash
git clone https://github.com/MareckZMH/teacher.git
python scripts/install.py
```

## Updating

Update to the latest version without losing any data:

  bash install.sh update

Or inside a session:
  "update teacher skill"

Your learning data, sessions, courses, and progress
are never touched during updates. Only the skill 
code is updated.

To check if an update is available:
  python scripts/install.py --check-update

## Usage

  Start learning:
    "teach me Python"
    "teach me React Native from beginner"
    "teach me Clean Code: /path/to/book.pdf"
    "I want to understand async/await"
    "quiz me on SQL"

  Course management:
    "learn Python in 6 weeks"
    "continue my Python lesson"
    "show my course progress"
    "am I on track?"

  Review and testing:
    "quick warmup"
    "test me on Python"
    "exam on unit 2"
    "debate me on closures"

  Submissions:
    "check submissions"
    "I dropped my homework"
    "grade my file"

  Analytics:
    "my learning DNA"
    "show concept graph"
    "generate portfolio"
    "compare me to others"
    "my mistakes"

  System:
    "switch user"
    "install plugin [url]"
    "list plugins"
    "update teacher skill"
    "teacher mode off"

## 🎭 Teacher Personalities

Choose how you want to be taught on first session:

| Mode | Style |
|------|-------|
| 😄 Humorous | Analogies, wit, light sarcasm — still strict |
| 📐 Strict | Clinical, direct, no jokes, high standards |
| 🎯 Adaptive | Reads your energy, shifts between modes |

The personality persists across sessions. 
Change it anytime: "switch to strict mode"

## 📚 Full Course Mode

Commit to a real learning schedule:

  "learn Python in 6 weeks"
  "I want to master React Native in 2 months"

The skill:
- Builds a weekly schedule
- Tracks your pace honestly
- Tells you if you're behind
- Pushes harder when you're coasting
- Generates homework every session
- Runs unit exams at milestones

## 🧬 Learning DNA

After 3+ sessions the skill analyzes how you 
specifically learn and generates your Learning DNA:
- Your optimal session length
- Your strongest question type  
- Your mastery speed vs average learners
- Your retention strength
- 3-5 personal insights

  "my learning DNA" → see your profile

## 🔌 Plugin Platform

Extend the skill with community plugins:

  # Install a plugin
  "install plugin https://github.com/user/plugin-name"
  
  # List installed plugins
  "list plugins"

Plugins can add new question types, scoring models,
report formats, and session commands. They cannot
override the Socratic rules or disable warmup.

Build your own plugin — see 
scripts/plugins/plugins/example_plugin.py

## Parenthesis Mode

When you're coding and hit a gap, ask *"wait how does X work?"*. The teacher opens a bracket, teaches it, closes it, and returns you to your work.

**Example:**
- **User:** "Why is my useEffect running twice?"
- **Teacher:** "I've opened a teaching bracket for React lifecycle. Before I tell you, what is the 'Strict Mode' setting in your `index.js`?"
- **[Lesson happens]**
- **Teacher:** "Bracket closed. We were working on your API integration. Back to it."

## Your Data

All data lives locally on your machine. You own it.

  ~/.gemini/teacher/
  ├── profile.json          # your learning profile
  ├── dna.json              # your learning DNA
  ├── spaced_repetition.json
  ├── accountability.json   # streak and absence log
  ├── mistake_patterns.json
  ├── sessions/             # full session logs
  ├── subjects/             # per-subject curriculum + mastery
  ├── courses/              # active course plans
  ├── exams/                # exam records
  ├── submissions/          # homework/exam file submissions
  ├── concept_graphs/       # per-subject concept graphs
  ├── portfolio/            # generated portfolios
  ├── reminders/            # daily study reminders
  ├── plugins/              # installed plugins
  └── users/                # multi-user profiles

  ~/teacher-sessions/       # readable Markdown + HTML reports

Reset a subject:
  rm ~/.gemini/teacher/subjects/your-subject.json

Reset everything:
  rm -rf ~/.gemini/teacher && rm -rf ~/teacher-sessions

## File Structure

  teacher-skill/
  ├── SKILL.md                        # agent entry point
  ├── README.md                       # documentation
  ├── CHANGELOG.md                    # version history
  ├── skill.json                      # universal agent config
  ├── package.json                    # optional dependencies
  ├── install.sh                      # universal installer
  ├── .gitignore
  ├── references/
  │   └── pedagogy_notes.md           # teaching philosophy
  └── scripts/
      ├── install.py                  # first-run + update
      ├── accountability/
      │   └── accountability.py       # streak + absence
      ├── analytics/
      │   ├── concept_graph.py        # dependency map + HTML
      │   ├── learning_dna.py         # learning profile
      │   ├── mistake_patterns.py     # recurring error tracker
      │   └── portfolio_generator.py  # HTML portfolio
      ├── content/
      │   └── content_engine.py       # content briefs
      ├── core/
      │   └── socratic_engine.py      # teaching loop brain
      ├── debate/
      │   └── debate_engine.py        # debate mode
      ├── interaction/
      │   ├── feynman.py              # feynman check
      │   ├── quiz_engine.py          # question scaffolds
      │   └── warmup.py               # session warmup
      ├── learning/
      │   ├── course_engine.py        # full course management
      │   ├── curriculum_builder.py   # lesson plan builder
      │   ├── exam_engine.py          # exam generation + scoring
      │   ├── homework_engine.py      # homework generation
      │   ├── mastery_model.py        # mastery scoring
      │   ├── progress_tracker.py     # concept progress
      │   ├── scheduler.py            # SM-2 spaced repetition
      │   └── submission_handler.py   # file + paste submissions
      ├── memory/
      │   ├── memory.py               # central read/write
      │   ├── parenthesis.py          # mid-task brackets
      │   ├── profile_builder.py      # first-session setup
      │   ├── recover_session.py      # crash recovery
      │   └── session_manager.py      # session lifecycle
      ├── personality/
      │   └── personality_engine.py   # teacher personality
      ├── plugins/
      │   ├── plugin_loader.py        # plugin platform
      │   └── plugins/
      │       ├── example_plugin.py   # example plugin
      │       └── plugin.json         # example manifest
      ├── reporting/
      │   └── session_report.py       # honest reports
      ├── social/
      │   └── peer_comparison.py      # benchmark comparison
      ├── users/
      │   └── user_manager.py         # multi-user support
      └── ux/
          ├── pomodoro.py             # pomodoro timer
          └── voice_formatter.py      # voice-friendly output

## Requirements

- Python 3.10+
- Any of: Gemini CLI, Claude Code, GitHub Copilot, Cursor
- No required external packages (stdlib only)
- Optional: pip install pdfplumber (enhanced PDF parsing)
- Optional: npm install (Mermaid diagram tools)
- Works on Linux, macOS, Android (Termux)
- Fully offline after install

## Philosophy

Struggle is the mechanism of learning. If you don't struggle, you're not learning; you're just consuming. This skill ensures you stay in the "growth zone" by refusing to solve your problems for you, but guiding you until you can solve them yourself.

"The harder it feels, the more it's working."

## License

MIT
