#!/usr/bin/env python3
import re
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

"""
voice_formatter.py — Formats agent output for voice-friendly delivery.
"""

def format_for_voice(text: str) -> str:
    """Removes markdown and structures for speech."""
    # Remove bold, italics, code blocks, headers
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    text = re.sub(r'#+\s+', '', text)
    
    # Remove structural symbols
    text = text.replace('→', ' which means ')
    text = text.replace('─', '')
    text = text.replace('╭', '')
    text = text.replace('╰', '')
    text = text.replace('|', '')
    
    # Format lists as sentences
    lines = text.split('\n')
    formatted_lines = []
    list_count = 0
    
    for line in lines:
        line = line.strip()
        if not line: continue
        
        if line.startswith('- ') or line.startswith('* '):
            list_count += 1
            prefix = "First, " if list_count == 1 else "Second, " if list_count == 2 else "Next, "
            formatted_lines.append(prefix + line[2:].strip() + ".")
        else:
            list_count = 0
            formatted_lines.append(line)
            
    # Ensure sentences end with periods for pauses
    text = " ".join(formatted_lines)
    text = re.sub(r'([a-zA-Z])\n', r'\1. ', text)
    
    return text

def is_voice_mode(profile: dict) -> bool:
    return profile.get("voice_mode", False)

def toggle_voice_mode(profile: dict) -> dict:
    profile["voice_mode"] = not profile.get("voice_mode", False)
    return profile

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(format_for_voice(" ".join(sys.argv[1:])))
