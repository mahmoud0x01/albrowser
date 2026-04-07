"""JSON-based persistence for history and bookmarks."""

import json
import os


def load_json(path: str) -> list:
    """Load a JSON file and return its contents as a list."""
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    return []


def save_json(path: str, data: list) -> None:
    """Save data to a JSON file, creating parent dirs if needed."""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
