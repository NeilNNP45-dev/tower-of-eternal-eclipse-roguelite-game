import json
from pathlib import Path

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

    with SAVE_FILE.open("w") as file:
        json.dump(data, file, indent=4)

def load_game():
    try:
        with SAVE_FILE.open() as file:
            return json.load(file)
    except FileNotFoundError:
        return None
