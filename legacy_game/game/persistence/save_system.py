import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import time_ns

SAVE_FILE = Path(__file__).resolve().parents[2] / "save.json"


def save_game(game_state):
    data = {
        "saved_levels": game_state.saved_levels,
        "saved_exp": game_state.saved_exp,
        "saved_exp_needed": game_state.saved_exp_needed,
        "wins": game_state.wins,
        "resets": game_state.resets,
        "saved_class": game_state.saved_class
    }

    pending = None
    try:
        with NamedTemporaryFile("w", dir=SAVE_FILE.parent, suffix=".tmp", delete=False) as file:
            pending = Path(file.name)
            json.dump(data, file, indent=4)
            file.flush()
            os.fsync(file.fileno())
        os.replace(pending, SAVE_FILE)
    except OSError:
        print("Could not save progress. Check disk space and file permissions.")
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def load_game():
    try:
        raw = SAVE_FILE.read_bytes()
    except FileNotFoundError:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
        numbers = ("saved_levels", "saved_exp", "saved_exp_needed", "wins", "resets")
        if (isinstance(data, dict)
                and all(type(data.get(k)) is int and data[k] >= 0 for k in numbers)
                and data["saved_exp_needed"] > 0
                and data.get("saved_class") in (None, "Knight", "Mage", "Archer", "1", "2", "3", 1, 2, 3)):
            data.setdefault("saved_class", None)
            return data
    except (ValueError, RecursionError):
        pass

    backup = SAVE_FILE.with_suffix(f".{time_ns()}.bak")
    with backup.open("xb") as file:
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())
    print(f"Invalid save. Original copied to {backup.name}. Starting a fresh game.")
    return None
