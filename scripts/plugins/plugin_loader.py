#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import importlib.util

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from users.user_manager import get_user_data_dir

"""
plugin_loader.py — Full plugin platform for the teacher skill.
"""

def get_plugin_dir() -> Path:
    pdir = get_user_data_dir() / "plugins"
    pdir.mkdir(parents=True, exist_ok=True)
    return pdir

def get_registry_path() -> Path:
    return get_user_data_dir() / "plugin_registry.json"

def load_registry() -> dict:
    path = get_registry_path()
    if not path.exists():
        return {"plugins": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return {"plugins": []}

def save_registry(registry: dict) -> None:
    get_registry_path().write_text(json.dumps(registry, indent=2), encoding="utf-8")

def install_plugin(repo_url: str) -> dict | None:
    plugin_name = repo_url.split("/")[-1].replace(".git", "")
    target_dir = get_plugin_dir() / plugin_name
    
    if target_dir.exists():
        shutil.rmtree(target_dir)
        
    try:
        subprocess.check_call(["git", "clone", repo_url, str(target_dir)])
        
        manifest_path = target_dir / "plugin.json"
        if not manifest_path.exists():
            print(f"Error: No plugin.json found in {repo_url}")
            shutil.rmtree(target_dir)
            return None
            
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        
        registry = load_registry()
        # Remove if exists
        registry["plugins"] = [p for p in registry["plugins"] if p["name"] != manifest["name"]]
        registry["plugins"].append(manifest)
        save_registry(registry)
        
        return manifest
    except Exception as e:
        print(f"Error installing plugin: {e}")
        return None

def load_plugins() -> list[dict]:
    registry = load_registry()
    loaded = []
    
    for p_info in registry["plugins"]:
        plugin_path = get_plugin_dir() / p_info["name"] / p_info["entry_point"]
        if not plugin_path.exists():
            continue
            
        try:
            spec = importlib.util.spec_from_file_location(p_info["name"], plugin_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            # Store module in loaded plugins if needed
            loaded.append(p_info)
        except Exception as e:
            print(f"Error loading plugin {p_info['name']}: {e}")
            
    return loaded

def list_plugins() -> str:
    plugins = load_plugins()
    if not plugins: return "🔌 No plugins installed."
    
    lines = ["🔌 Installed plugins:"]
    for p in plugins:
        lines.append(f"- {p['name']} v{p['version']} by {p['author']}")
        lines.append(f"  {p['description']}")
    return "\n".join(lines)

def uninstall_plugin(plugin_name: str) -> bool:
    target_dir = get_plugin_dir() / plugin_name
    if target_dir.exists():
        shutil.rmtree(target_dir)
        registry = load_registry()
        registry["plugins"] = [p for p in registry["plugins"] if p["name"] != plugin_name]
        save_registry(registry)
        return True
    return False

if __name__ == "__main__":
    if "--load" in sys.argv:
        load_plugins()
        print("OK")
    elif "--list" in sys.argv:
        print(list_plugins())
