# Tower of Eternal Eclipse · 2D edition v1.0

Yesterday the hill was bare. Today a tower stands against the black sun.

![An Archer faces a Remnant in the mirror arena](screenshots/shadow-duel.png)

## Launch

On Windows, double-click **Play Eclipse.cmd** in the project root. It uses Python 3.13 and Pygame 2.6.1. The alternative entry point is `python play.py`. On Windows, that launcher can find the 3.13 installation when another Python is first on PATH.

For a fresh installation, use a writable folder and run the following from the project root.

```powershell
py -3.13 -m pip install -r requirements-eclipse.txt
py -3.13 play.py
```

On Linux or macOS use Python 3.13 with the same dependency and run `python3 play.py`. These platforms have not been tested. No server, login, or network connection is needed to play.

## Try a Shadow Duel

Press **P** at the title, pick a class, then press **1** to begin. Practice gives you every technique available to that class. You can retry or leave from the pause menu. Practice never touches your journey.

In a climb, investigate Floor 7 for a choice that affects your first duel. Watch your reflection after Floor 10. The first duel allows free retries until you win it. Later losses erase the timeline, even after restarting the climb. The opponent copies your current class and every learned technique. Your equipment contributes to your stats. Potions are unavailable inside the mirror.

| Keyboard | Shadow Duel action |
| --- | --- |
| A, D | Move left or right. You turn to face the Remnant automatically |
| W, S | Jump or duck under a projectile |
| J, K | Light or heavy attack |
| Toward opponent + J | Lunge |
| S + K | Sweep |
| W then K | Flying kick |
| J, J, K | Chain two light strikes into a finisher. Tap in sequence as each attack finishes |
| Shift | Hold to block. Press just before impact to parry and strengthen your counter |
| Space | Dodge backwards, or hold a direction to roll that way |
| L, U | Ranged attack or magic |
| Q, E, I | Cycle techniques with Q or E, then use the selected technique with I |
| Esc | Pause and save. Leaving the window also pauses the fight |

Duels use real time. The regular Battle Room resumes its turn-based rules after the encounter. If a duel interrupts a boss floor, you still face the boss with a stronger opening hit. Floors 50 and 100 always belong to the Shadow and the Forgotten One.

## First climb

1. Choose **New journey**, type a name, and click a class. Use letters for the name. Number keys 1–3 select a class. Knight is the most forgiving starting choice.
2. Choose why you enter. Floor 0 is the threshold. The first fight is on Floor 1.
3. Talk to Mira or investigate. Exploring is free. Pick one side room if you want its offer. Even leaving that room uses the visit.
4. Enter the **Battle Room**. Read the enemy's next move beside its health bar. You act first. Damage previews are before random critical hits and grazes. Your block applies to the immediate reply.
5. Use **Brace** ahead of a large hit. It blocks 85%, restores stamina and mana, and adds 45% to your next damaging move. A seal disables attacks above 1.5x for one action. Strike and Brace remain free.
6. Spend level points in **Character** when you reach a lobby. A weapon improves both attack types. Armour raises guard. An accessory adds agility. Your first item in an empty slot equips automatically. Later pieces go into storage.
7. Keep an eye on health. Use red phials from the Pack or visit a Sanctuary. Phials take a turn in combat. Stamina and mana refill after every win. Normal victories restore 4% of max health. Bosses grant one choice, which can be a full heal.
8. Investigating and reading can preserve fragments in your journal. Three prepare a stronger opening hit on Floor 50. Six do the same on Floor 100. Helping travellers also earns supplies.

## Controls

| Input | Action |
| --- | --- |
| Left click or displayed number | Select an available action |
| 6 in combat after learning a skill | Open Techniques, then select a move |
| C | Character and attribute allocation |
| B | Pack, equipment and supplies |
| J | Journal, recent actions and ability book |
| Esc or right click | Back or pause |
| F11 | Toggle fullscreen |
| H on the title screen | How to play |

### Equipment and supplies

Press **B** to open the Pack. Pick **S** for supplies or **E** for equipment. Click or press a number to inspect a piece, then **F** to equip or remove it. The replaced piece stays in your pack. Use **U** to upgrade the selected piece, even if stored. Each piece has four ranks. Lobby upgrades cost 50% more than a Forge. One discounted upgrade uses the Forge visit. In Supplies, **U** uses the selected phial or salt. Inspecting a supply costs no turn.

Press **J**, then **2** to open the ability book. A and D turn pages in the book and equipment list.

![Inspecting an Archer technique](screenshots/ability-book.png)

### Sound

Open **Audio** with **M** at the title or through the pause menu. Music and effects have independent levels saved to `eclipse-audio.json`. Use **T** for a test bell. If you hear nothing, check the system output and application volume, then press **R** to restart the mixer. Window resizing preserves the scene's aspect ratio.

## Saves and resets

The game autosaves after each decision to `eclipse-save.json` beside `play.py`. A duel saves on entry, pause, clean exit and resolution. Continue resumes after a countdown. Extract the whole ZIP before playing. To move your journey, close the game and copy the save and any backups alongside the new launcher. Only run one game window at a time.

- **Starting over** replaces the active journey after confirmation. The previous readable journey becomes `eclipse-save.bak`, replacing any older backup of that name. Ordinary autosaves leave this backup alone.
- **Restore** with **R** on the title screen. Check the name, class and floor, then confirm. The game keeps a separate numbered copy of the displaced save. Cancel to leave both files untouched.
- **Retry loading save** appears if the file is inaccessible. Close any program using the save, check permissions and press **1**. You can still practise a duel while the save is locked.
- **Damaged or incompatible saves** are copied byte for byte to `eclipse-save.<timestamp>.bak` before replacement. If a backup fails, the game leaves the active file alone. To recover a numbered copy manually, close the game, keep a copy of your current save and copy the chosen backup to `eclipse-save.json`.

v0.4 and v1.0 share save format 2. v0.3 saves upgrade to format 2 when written. Keep a separate copy if you plan to return to v0.3. The terminal game's `save.json` stays separate.

Defeat restarts the climb at Floor 0. You keep your level, XP, manual points, and journal discoveries. Choose **Reconsider** to refund your manual points. Equipment, gold, supplies, trust, and learned skills vanish. The Shadow and the Forgotten One gain power. Boss floors provide no checkpoints.

The ending is provisional. After the final gift, your completed journey remains available from Continue until you choose a new one.

## Development

Run from the project root.

```powershell
py -3.13 -m unittest discover -s tower/tests -v
py -3.13 -m tower.simulate -n 30
```

The engine and simulation use the standard library. The UI tests run with SDL's dummy display and audio drivers and skip if Pygame is unavailable. The 2D simulator works independently of the terminal edition and its tools.

See [the design record](DESIGN.md) for the plan, balance model, lore decisions, test results, and remaining work.
