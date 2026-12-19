# Tower of Eternal Eclipse

*Yesterday the hill was bare. Today a tower stands against the black sun.*

A 2D roguelite RPG. Climb 100 floors as a Knight, Archer or Mage. Read your enemy’s next move in turn-based battles, then face a reflection that knows your techniques in a real-time Shadow Duel.

![An Archer fires a volley at their reflection in a Shadow Duel](tower/shadow-duel.png)

## Play v0.4 on Windows

1. Install Python 3.13 with the Windows Python launcher.
2. Download the repository using **Code → Download ZIP** and extract it, or clone it with Git.
3. Open PowerShell in the folder containing `play.py`. Install Pygame once and start the game.

```powershell
py -3.13 -m pip install -r requirements-eclipse.txt
py -3.13 play.py
```

Next time, double-click **Play Eclipse.cmd**. The game runs offline. See the [player guide](tower/README.md) for other platforms, combat controls and equipment.

## Your first climb

Choose **New journey** to enter the tower. Try the Knight for a forgiving first run. When an enemy prepares a heavy hit, use **Brace** to soften the blow and power up your next attack.

| At the title screen | Action |
| --- | --- |
| **H** | Learn the controls |
| **P** | Practise a Shadow Duel without affecting your journey |
| **M** | Adjust music and sound effects |

Defeat sends you back to the entrance. You keep your level, experience and journal discoveries. Your journey autosaves to `eclipse-save.json` beside `play.py`. Copy that file before changing computers or replacing the game folder.

## Development

The [source, art and music](tower/) are in `tower/`. The [design notes](tower/DESIGN.md) cover combat, progression and balance testing and contain story spoilers.

Run the automated tests from the project root with Pygame installed.

```powershell
py -3.13 -m unittest discover -s tower/tests
```

The [terminal edition archive](legacy_game/README.md) preserves v0.1, Autobot and the Luna notebooks. Their tools and dependencies are optional.

## License

This project is open for learning and educational purposes.
