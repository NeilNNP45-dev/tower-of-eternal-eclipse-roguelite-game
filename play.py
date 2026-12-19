"""Launch the game. Windows machines may have several Python installations."""
import os
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


def main():
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    if not find_spec("pygame"):
        if sys.platform == "win32" and shutil.which("py") and "--direct" not in sys.argv:
            command = ["py", "-3.13"]
            if subprocess.call(command + ["-c", "import pygame"], stderr=subprocess.DEVNULL) == 0:
                return subprocess.call(command + [str(Path(__file__).resolve()), "--direct"])
        print("Install Pygame with: python -m pip install -r requirements-eclipse.txt")
        return 1
    from tower.ui.app import main as play
    return play()


if __name__ == "__main__":
    sys.exit(main())
