"""Load and save local user preferences in settings.json."""
import json
from pathlib import Path

SETTINGS_PATH = Path(__file__).with_name("settings.json")
DEFAULTS = {
    "snake_color": [75, 210, 130],
    "grid": True,
    "sound": False
}

def load_settings():
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        result = DEFAULTS.copy()
        result.update(data)
        color = result.get("snake_color", DEFAULTS["snake_color"])
        if not (isinstance(color, list) and len(color) == 3 and all(
            isinstance(v, int) and 0 <= v <= 255 for v in color
        )):
            result["snake_color"] = DEFAULTS["snake_color"]
        result["grid"] = bool(result.get("grid", True))
        result["sound"] = bool(result.get("sound", False))
        return result
    except (OSError, ValueError, TypeError):
        return DEFAULTS.copy()

def save_settings(settings):
    SETTINGS_PATH.write_text(
        json.dumps(settings, indent=4), encoding="utf-8"
    )
