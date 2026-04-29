# Changelog

## [1.1.0] — 2026-04-29

### Added
- Learning DNA: deep profile of how you learn, benchmarked against learning science data.
- Concept graph: visual dependency map per subject, exported as interactive HTML.
- Mistake pattern library: tracks and names recurring errors across sessions.
- HTML learning portfolio with mastery charts, concept graph, exam results, DNA insights.
- Accountability system: streak tracking, absence detection, daily reminder files.
- Peer comparison against learning science benchmarks.
- Voice-friendly output mode.
- Pomodoro integration (25/5 timer built into sessions).
- Socratic debate mode: agent defends a position, you argue against it.
- Multi-user support with isolated data per user.
- Plugin platform: install plugins via GitHub URL, add new question types, scoring models, commands.
- Example plugin: real-world-cases question type.
- Self-update: bash install.sh update
- Pre-session energy check (1-5 scale).
- Prerequisite enforcement via concept graph.
- Automatic mistake pattern resolution on mastery.

### Changed
- skill.json version bumped to 1.1.0.
- install.py now supports --update and --check-update.
- install.sh now supports update command.
- All data paths now user-aware (multi-user support).
- Session close now auto-resolves mistake patterns and updates concept graph scores.

## [1.0.0] — Initial Release

### Added
- Full Socratic teaching loop with hard pushback
- SM-2 spaced repetition scheduler
- Mastery model with forgetting curve decay
- Feynman check (standard + 5-year-old mode)
- Parenthesis mode for mid-task learning brackets
- Session crash recovery
- First-session profile builder
- Book/PDF curriculum builder
- Per-session honest markdown reports saved to ~/teacher-sessions/
- Bilingual support (English / French) with auto-detect
- Mermaid.js diagrams for visual concepts
- Adaptive difficulty escalation on correct streaks
- Concept dependency checking before teaching
- Expert user detection and escalation
- Full course engine with weekly scheduling and timeframe commitment
- Homework generation, submission, verification, and enforcement
- Teacher personality engine (humorous / strict / adaptive)
- Learner profiling that deepens across sessions
- Real-time pace tracking with honest pace messages
- Push/ease mechanics based on learner performance patterns
- Breakthrough detection and celebration
- Course progress summary shown at every session start
- Session opener that adapts to days since last session
- Dual-mode submission system (file drop + inline paste)
- Watched submission folders: ~/.gemini/teacher/submissions/ and ~/.agent/teacher/submissions/
- Auto-scan for submission files at session start
- Exam engine with unit and full-subject scope
- Inline exam delivery (question by question)
- File-based exam submission with auto-parsing
- Exam reports saved to ~/teacher-sessions/
- Failed exam retake scheduling (2-day cooldown)

