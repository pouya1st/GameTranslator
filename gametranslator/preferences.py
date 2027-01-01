"""Small, per-user preferences shared by the desktop interface."""
import json
from pathlib import Path
from .paths import settings_file

DEFAULTS = {"language": "en", "theme": "light", "check_updates": True, "low_power": True}


def preference_path():
    return settings_file().with_name("preferences.json")


def load_preferences(path=None):
    try:
        data = json.loads((path or preference_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return {"language": data.get("language") if data.get("language") in ("en", "fa") else "en",
            "theme": data.get("theme") if data.get("theme") in ("light", "dark") else "light",
            "check_updates": bool(data.get("check_updates", True)),
            "low_power": bool(data.get("low_power", True))}


def save_preferences(data, path=None):
    target = path or preference_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
