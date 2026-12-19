# Tower of Eternal Eclipse · 2D game

[Player guide](docs/PLAYER_GUIDE.md) · [Save recovery](docs/PLAYER_GUIDE.md#saves-and-resets) · [Design notes](docs/DESIGN.md)

To play, open **Play Eclipse.cmd** in the [project root](../) or run `python play.py` there.

## Find your way around

| Folder | What’s inside |
| --- | --- |
| [Characters](characters/) | [Hero progression](characters/hero.py), [abilities](characters/abilities.py), [enemies and bosses](characters/enemies.py) |
| [Gameplay](gameplay/) | [The climb](gameplay/run.py), [world and rooms](gameplay/world.py), [combat](gameplay/combat.py), [Shadow Duels](gameplay/duel.py), [items](gameplay/items.py), [balance](gameplay/balance.py) and [saves](gameplay/storage.py) |
| [User interface](ui/) | [Window and input](ui/app.py), [screens](ui/screens.py), [menus](ui/panels.py), [drawing tools](ui/interface.py), [sprites](ui/art.py) and [duel animation](ui/arena.py) |
| [Assets](assets/) | [Artwork](assets/images/) and [music tracks](assets/music/) used by the game |
| [Audio](audio/) | [Playback and sound effects](audio/sound.py) and [music composition](audio/compose.py) |
| [Simulation](simulate/) | [Automated player decisions](simulate/policy.py) and the [balance report](simulate/__main__.py) |
| [Tests](tests/) | Checks for gameplay, duels, saves, controls, rendering and audio |
| [Documentation](docs/) | Guides, design notes and [screenshots](docs/screenshots/) |

## Run checks

From the project root, run the tests and simulate 30 climbs per class.

```powershell
py -3.13 -m unittest discover -s tower/tests
py -3.13 -m tower.simulate -n 30
```
