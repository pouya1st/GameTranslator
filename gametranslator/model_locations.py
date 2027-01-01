"""Remember external model folders without copying the user's files."""
import json
from .paths import data_root
from .model_manager import locate_model


def locations_file():
    return data_root() / "model-locations.json"


def load_locations():
    try:
        value = json.loads(locations_file().read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def remember_model(engine, folder):
    found = locate_model(engine, folder)
    if found is None:
        return None
    locations = load_locations()
    locations[engine] = str(found.resolve())
    target = locations_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(locations, ensure_ascii=False, indent=2), encoding="utf-8")
    return found
