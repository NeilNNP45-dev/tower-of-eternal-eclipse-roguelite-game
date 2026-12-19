# Tower of Eternal Eclipse · Game design document v1.0

These notes describe the rules, story and balance of the 2D game. **Spoiler warning** for boss encounters and the ending.

## Plan and implementation status

| Stage | Status | Evidence |
| --- | --- | --- |
| Read v0.2, inspect game, saves, AutoBot, reports and Luna | Complete | Original behaviour and differences recorded below |
| Isolate the Python rules and expose a simulation interface | Complete | `tower.gameplay.run.Run`, no Pygame imports in the rules |
| Build and test combat, classes, items and progression | Complete | `tower/characters/hero.py`, `tower/gameplay/combat.py`, `tower/characters/abilities.py`, `tower/gameplay/items.py`, `tower/gameplay/balance.py` |
| Populate the climb and attach choices to the reset story | Playable | Six regions, a mirror arena, 100 battle floors, 20 boss floors, 18 ordinary enemy entries, eight side room types |
| Add a 2D client and local persistence | Complete | `play.py`, `tower/ui/app.py`, `tower/ui/screens.py`, `tower/ui/interface.py`, `tower/ui/art.py`, `tower/audio/sound.py`, `tower/gameplay/storage.py` |
| Balance and presentation review | Partial | Automated climbs and offscreen Pygame testing completed. Human playtesting remains |
| Story | In progress | The ending is provisional |

## Established rules

The tower appeared without warning. The challenger enters voluntarily. Death erases a timeline. The Forgotten One absorbs its power and remembers everything. The player knows a reset occurred. Other characters have no such knowledge. The antagonist embodies what the player becomes after countless resets erode purpose, identity, and humanity until the tower and climber are one. He perpetuates the cycle to gain power.

The three classes share Health, Stamina, Mana and five attributes. Ordinary combat is turn-based. Shadow Duels play out in real time. Every landing offers exploration, at most one side room, and a mandatory fight. Winning closes the landing. Bosses appear every fifth floor. They award one choice without automatic healing or a checkpoint. Defeat removes possessions and returns the player to Floor 0. Floor 50 belongs to the Shadow and Floor 100 to the Forgotten One.

## Implementation decisions

### Climb and discoveries

Floor 0 asks the player's reason for entering. It affects the ending text. Floors 1–100 have lobbies. Three side rooms are offered at a time. The first landing guarantees gear, training and technique options. Every third landing includes a sanctuary. A forge only appears with eligible gear. Entering a room commits the visit. A player can also investigate once for free.

| Floors | Region | Ordinary encounters | Boss order |
| --- | --- | --- | --- |
| 1–15 | The Forest of THE LOST ONES | Slime, wolf, bandit | Lost Protector, Thorn Matriarch, Warden of Roots |
| 16–30 | The Dungeon of THE DEAD | Zombie, orc, skeleton | Lich King, Ossuary Marshal, Tithe Collector |
| 31–45 | The Cave of THE HOLLOWS | Goblin, ogre, glass spider | Hollow Man, Mother of Glass, Blind Huntsman |
| 46–60 | The Still Hours | Rime moth, bell hound, watchman | Shadow, Keeper of Seconds, Winter Dial |
| 61–80 | The Cinder Archive | Ink thief, ash reader, spine weaver | Red Librarian, Bookbinder, Nameless Duke, Last Scribe |
| 81–100 | The Crown of Night | Dawn eater, last sentry, pale wolf | Sunless Seraph, Vesper Knight, Empty Crown, Forgotten One |

Mira stitches bells into a blue coat to lead the lost home. She appears at the start of each region. Help earns a red phial and trust, with an extra phial and sun salt every third favour. Three favours change the final scene. Trust resets when the timeline does. The journal preserves six fragments, one per region. The next investigation after a discovery opens a local choice between health and gold. Three fragments grant a 45% first-hit bonus against the Shadow. All six grant it against the Forgotten One. This bonus uses the same state as Brace and cannot stack with it.

The provisional ending leaves the final door ajar. It makes no permanent decision about the fate of the tower, the antagonist, or the erased timelines.

### Shadow Duels and the first thirty floors

The Remnant mirrors the player’s class and learned abilities.

- Floor 3 introduces the moving charcoal drawing. Investigating the abandoned camp on Floor 7 offers a bell that delays the first Remnant by 100 ticks, or a chance to study its tracks for a 60% first-hit bonus. Floor 10 foreshadows the double in silk. The Matriarch swaps to a web, pounce and crushing pattern at half health.
- The first intrusion falls on a seeded random floor from 11 to 20. The next follows 10–18 floors later, shifted one step if necessary to avoid 50. No intrusions at 100. Defeat schedules a fresh sequence. An existing version 1 save beyond Floor 10 gets the next interval from its current position.
- The Forgotten One lends an erased life the shape and techniques of the current player. The copy has no independent memory of the reset. On a first climb he uses the player’s shadow. After the duel, the climber chooses a shard worth gold and salt or a heal and red phial. A duel replaces a normal fight. On a regional boss floor it precedes the boss and primes a riposte.
- Floor 21 acknowledges a fallen double. Floor 27 introduces the erased expedition ledger. On Floor 30 crossing half health triggers Collect, even when Siphon heals the boss back over the threshold. Bracing against Collect marks the boss in addition to the normal riposte.
- `tower/gameplay/duel.py` advances at 60 ticks per second independently of drawing. Both fighters use the same move definitions and current technique list. The AI chooses by distance, learns to duck some projectiles at higher difficulty, and can block, parry and roll. It does not replay a recorded player input stream. Archer moves fastest, Knight moves slowest. Gear and attributes affect damage, guard or resources.
- First duel only, the player starts with at least half health and loses no progress on defeat. Later deaths trigger a normal reset. Remnant starting health rises from 60% to 95% of the player's maximum across wins. Difficulty caps after five wins. A guard timed within ten ticks parries. Special techniques share a cooldown. A landable three-hit chain uses separate J, J and K presses and a short input buffer.
- Practice is a separate transient run, available with P on the title screen. It includes all common and class moves and never writes the campaign save. See the [control sheet](PLAYER_GUIDE.md) for keyboard inputs.

### Player and progression

Attributes are listed in the order Vitality, Might, Focus, Guard and Agility.

| Class | Starting values | Automatic gain per level | Passive |
| --- | --- | --- | --- |
| Knight | 12, 7, 4, 9, 4 | 2, 1, 0, 1, 0 | 10% less incoming damage |
| Archer | 8, 9, 4, 4, 11 | 1, 1, 0, 0, 2 | +8 percentage points to critical chance |
| Mage | 7, 4, 12, 5, 6 | 1, 0, 2, 1, 0 | 20% more mana |

Level starts at 1 and caps at 60. Each level gives two manual points. The next level costs 90 + 15 × (level − 1) XP. A normal win pays 80 + floor XP, doubled for bosses. Training pays 55 + floor. Level gains raise maximum health without healing the player. Full retention is provisional. Lowering `Rules.retention` scales levels above level 1 and refunds the retained manual points if levels are lost. Partial XP is lost only if levels drop. After defeat, players can also freely reassign manual points.

Health is 68 + 6 × Vitality. Stamina is 18 + Vitality. Mana is 12 + 2 × Focus before the Mage passive. Physical and magical power start at 6 plus twice Might or Focus plus weapon power. Agility including gear adds 0.72 × Agility / (Agility + 90) to a base 4% crit rate, capped at 55% after the Archer bonus. Crit damage is 1.7x. No evasion or fleeing.

### Combat and techniques

A player action resolves before the telegraphed response. A defeated enemy cannot reply. Guard multiplies incoming damage by 45 / (45 + Guard), using 58% of Guard against magic. The player recovers 4 stamina and 3 mana after a response. Brace adds 10 stamina and 9 mana. Marks empower the next damaging hit by 80%. Cooldown counts future turns in this battle. Attacks above 1.5x are sealed for one action after a seal. Siphon heals the attacker for half the damage dealt. Frost and Entangle drain mana and stamina respectively.

| Access | Techniques |
| --- | --- |
| Everyone | Strike, Heavy blow, Spark, Brace |
| Common discoveries | Throw sand, Double kick, Feint, Hook |
| Knight | Shield rush, Protector's Honour, Bell strike, Last bastion |
| Archer | Pinning shot, Hollow's Bargain, Hunter's moon, Gold fletching |
| Mage | Frost veil, Lich's Greed, Black tide, Starfall |

The first class move is innate. Boss rewards teach the other three in order. The Ability Chamber has a 6% chance to offer a class move. All learned techniques remain usable during that life. The journal lists exact costs and waits from `tower/characters/abilities.py`. Honour restores 18% health. Bargain has a 25% chance to graze. Greed costs 20% maximum health from current health and deals 3x magical power. It cannot spend the last hit point. These adapt the old fixed heal, graze and instant erasure to a long campaign.

### Original boss source check

The original values come from the terminal edition in `legacy_game/game/`. See `content/world.py`, `engine/player.py`, `engine/battle.py`, `engine/level_up.py` and `main.py` in that folder.

| Original | Source behaviour | Adaptation |
| --- | --- | --- |
| Lost Protector | 300 HP, 30–50 basic, −30 to −10 strong, 1% crit. Strong endpoints decrease by 2 per reset. No separate seal found | Mercy heals up to max HP and seals strong attacks on the next action. The seal comes from the brief |
| Lich King | 200 HP, 15–25 basic, 50–100 strong, zero crit. The Protector had the higher basic range | Consistently powerful magic and the largest unmodified attack coefficient, Inferno at 2.75x. No random crits |
| Hollow Human | 250 HP, 0 basic, 6–10 strong with 100% crit and 10x multiplier | Miss alternates with guaranteed critical True shot. Its displayed damage already includes the multiplier |
| Shadow and Forgotten One | 500 and 1,000 HP in fixed encounters without reset scaling | Unique patterns, growing power, and a second attack sequence below half health at Floor 100 |

Original regional boss HP added twice the win count and 25, 15 or 20 per reset respectively. The new curve starts enemies at 59 + 10.4 × floor HP and 10 + 0.95 × floor power, before roster modifiers. Boss multipliers are 2.15 and 1.48. The original three gain up to 15% extra health with resets. Shadow and Forgotten One multiply both stats by 1 + 0.5 × resets / (resets + 6), approaching 1.5x. Their extra health factors are 1.20 and 1.40. Core tuning lives in `tower/gameplay/balance.py`. Content-specific coefficients and prices remain alongside their data in the corresponding modules.

### Equipment and economy

A weapon, armour piece and accessory can be worn at once. Items range from Common to Unique. Empty slots equip automatically. A filled slot sends the new item to reserve storage. The equipment tab supports swapping, removal and upgrades on stored and equipped pieces. No resale. Supplies stack. Red phials heal 42%, green and blue refill stamina and mana, and sun salt strengthens two attacks by 50%. Gold funds one purchase per merchant visit or one discounted upgrade per forge. Lobby upgrades cost 1.5 times the forge rate, rounded up. A weapon gains 3 power per rank and armour gains 2 guard and accessories gain 2 agility. Upgrades cost 18 × (rank + 1) + 4 × zero-based rarity, capped at four ranks. Gold and upgrades disappear with the timeline. Shop prices are provisional.

### Saves and simulations

JSON save format 2 migrates format 1 and includes reserve equipment, intrusion timing, both combatants, projectiles, buffered input and cooldowns. A duel writes on entry, pause, clean quit or resolution. A hard process stop can lose progress since the last write. Writes flush and sync a temporary file in the same directory before atomic replacement. Starting over or restoring requires a successful backup of any existing save. See [save recovery](PLAYER_GUIDE.md#saves-and-resets). Rolls derive from seed, reset count, floor, purpose and turn. Loading does not reroll a choice. Legacy saves and training files are independent.

```python
from tower.gameplay.run import Run
from tower.simulate import decide, play_duel

run = Run.new("Example", "Archer", seed=42)
while run.phase != "ending" and run.resets < 6:
    key, view = decide(run)
    run.act(key, view)
print(run.best, run.resets, run.hero.level)
```

Agents can query `run.choices()`, `run.choices("bag")` and `run.choices("stats")`. The full simulator also equips improved spare gear. Its duel policy uses the same movement and attack inputs as the frontend. The sample policy spends points, prioritises recovery, chooses class skills and better gear, and scores attack damage and blocking against enemy intent. It does not model every strategy. Its records stay in memory. It neither trains Luna nor imports the legacy AutoBot.

## Balance observations and limits

Early tuning let every class clear without a reset. Increasing enemy health and power and raising the cost of Greed made resource decisions more important. In the v1.0 run of 30 seeds per class, seeds 0–29, every simulation completed within the six-reset budget.

| Class | Clears | Mean resets | Mean final level |
| --- | ---: | ---: | ---: |
| Knight | 30/30 | 0.00 | 42.73 |
| Archer | 30/30 | 1.03 | 57.70 |
| Mage | 30/30 | 0.30 | 47.67 |

Knight is unusually forgiving with good use of Bell strike and blocking. Archer has the largest risk of a long replay, particularly at Floor 100. Full retention can trivialise early floors. A human playtest should check the length of restarts and the value of common moves compared with boss techniques. The automated policy seldom picks Brace. These numbers are not human win rates.

- The 2D client uses six illustrated battle stages and two original sprite atlases generated for the game. Some enemy variants share sprites and patterns. The arena, icons and earlier illustrations were generated with Imagegen. Original articulated fighters are drawn in code. Normal battles use movement, particles, blocking arcs and health changes. Duels use keyboard input only.
- Four original variations share a melodic theme. Vigil at the Gate accompanies exploration, Tempered Steel covers ordinary fights, Beneath the Crown covers bosses, and The Other Pulse accompanies duels. The WAV files ship with the game. Only rebuilding the music with `tower/audio/compose.py` requires NumPy. Effects are synthesised during mixer initialization. Separate levels and a test bell are in the audio panel.
- Exploration uses choices at a landing. There is no free walking. Regional details and room offers recur. Mira and the fragments are a limited narrative thread.
- The save has one slot and no legacy migration or cloud service. A second simultaneous game window could overwrite the first window's progress.
- Automated rendering used Windows with SDL dummy drivers. Physical display scaling, audio playback, other platforms and a full human playthrough remain unverified.
- A canonical ending, achievements, set bonuses, multiple campaigns per save, a packaged executable, and integration with Luna remain outside this build.
