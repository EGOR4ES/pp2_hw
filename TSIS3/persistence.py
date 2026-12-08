"""Loading / saving settings.json and leaderboard.json."""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE, "settings.json")
LEADERBOARD_FILE = os.path.join(BASE, "leaderboard.json")

DEFAULT_SETTINGS = {"sound": True, "car_color": "Red", "difficulty": "Normal", "name": ""}


def _read(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError as e:
        print("Could not save", path, e)


def load_settings():
    data = _read(SETTINGS_FILE, {})
    settings = dict(DEFAULT_SETTINGS)
    if isinstance(data, dict):
        settings.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
    return settings


def save_settings(settings):
    _write(SETTINGS_FILE, settings)


def load_scores():
    data = _read(LEADERBOARD_FILE, [])
    return data if isinstance(data, list) else []


def add_score(name, score, distance, coins):
    """Insert a score, keep the top 10, return the 1-based rank (or None)."""
    scores = load_scores()
    entry = {"name": name, "score": int(score), "distance": int(distance), "coins": int(coins)}
    scores.append(entry)
    scores.sort(key=lambda s: s.get("score", 0), reverse=True)
    scores = scores[:10]
    _write(LEADERBOARD_FILE, scores)
    for i, s in enumerate(scores):
        if s is entry or s == entry:
            return i + 1
    return None
