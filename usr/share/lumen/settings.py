"""Reading and writing ~/.config/lumen/settings.json."""

import json
import os

SETTINGS_FOLDER = os.path.join(
    os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "lumen"
)
SETTINGS_FILE = os.path.join(SETTINGS_FOLDER, "settings.json")


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        print(f"[ERROR] Cannot read {SETTINGS_FILE}: {e}")
        return {}


def save_settings(data):
    try:
        os.makedirs(SETTINGS_FOLDER, exist_ok=True)
        temp_file = SETTINGS_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        os.replace(temp_file, SETTINGS_FILE)
    except OSError as e:
        print(f"[ERROR] Cannot write {SETTINGS_FILE}: {e}")
