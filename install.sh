#!/bin/bash
# Teacher Skill — Universal installer
# Usage: bash install.sh [agent]
# Agents: gemini-cli, claude-code, copilot, cursor, universal

if [ "$1" == "update" ]; then
    python3 scripts/install.py --update
    exit 0
fi

AGENT=${1:-auto}
echo "🎓 Teacher Skill Installer"
echo "Agent: $AGENT"
python3 scripts/install.py --agent $AGENT

if [ $? -eq 0 ]; then
  echo "✅ Teacher skill installed successfully."
  echo "📖 Start a session: 'teach me [topic]'"
else
  echo "❌ Installation failed. Check Python 3.10+ is installed."
fi
