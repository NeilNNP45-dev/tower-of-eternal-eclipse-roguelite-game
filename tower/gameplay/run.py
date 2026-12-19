"""Public gameplay API. Query choices, then submit one enabled key with act()."""
from dataclasses import dataclass, field
import random

from . import combat
from ..characters.abilities import BOOK, COMMON, JOBS, known
from .balance import ATTRIBUTES, EXPLANATIONS, RULES
from ..characters.enemies import BOSSES, Enemy, encounter
from ..characters.hero import Hero
from .duel import Duel
from .items import Gear, RARITY, SUPPLIES, loot
from .world import ROOMS, TRACES, region_at


@dataclass(frozen=True)
class Choice:
    key: str
    hint: str
    enabled: bool = True


MOTIVES = {"Find the missing": "Follow the blue thread",
           "See the summit": "Chart a path to the eclipse",
           "Bring back proof": "Collect fragments of the tower"}


@dataclass
class Run:
    hero: Hero
    seed: int
    phase: str = "arrival"
    floor: int = 0
    resets: int = 0
    best: int = 0
    last: int = 0
    motive: str = ""
    favours: int = 0
    memories: list[int] = field(default_factory=list)
    rooms: list[str] = field(default_factory=list)
    room: str = ""
    searched: bool = False
    gift: Gear | None = None
    lesson: str = ""
    foe: Enemy | None = None
    log: list[str] = field(default_factory=list)
    next_duel: int = 0
    duels_won: int = 0
    duel: Duel | None = None
    omen: str = ""
    remnant_move: str = ""

    @classmethod
    def new(cls, name: str, job: str, seed: int):
        run = cls(Hero(name.strip()[:16] or "Ash", job).reborn(), seed)
        run.schedule()
        return run

    def schedule(self):
        rng = self.rng("duels")
        if self.floor < 11:
            self.next_duel = rng.randint(11, 20)
        else:
            self.next_duel = self.floor + rng.randint(10, 18)
        if self.next_duel == 50:
            self.next_duel += 1
        if self.next_duel >= 100:
            self.next_duel = 101

    def equipment(self, index, upgrade=False):
        h = self.hero
        forge = self.phase == "room" and self.room == "Forge"
        if (self.phase != "lobby" and not forge) or not 0 <= index < len(h.pieces()):
            raise ValueError("Equipment is locked")
        piece = h.pieces()[index]
        if upgrade:
            price = piece.cost if forge else (piece.cost*3+1)//2
            if h.gold < price or piece.rank >= RULES.upgrade_limit:
                raise ValueError("Unavailable upgrade")
            h.gold -= price
            piece.rank += 1
            self.record(f"Tempered {piece.label} for {price} gold.")
            self.phase = "lobby"
        else:
            verb = "Removed " if index < len(h.gear) else "Equipped "
            h.swap(index)
            self.record(verb + piece.label)

    @property
    def region(self):
        return region_at(self.floor)

    @property
    def meeting(self):
        return self.floor in (1, 16, 31, 46, 61, 81)

    def rng(self, purpose):
        return random.Random(f"{self.seed}/{self.resets}/{self.floor}/{purpose}")

    def record(self, line):
        self.log = self.log[-39:] + [line]

    def ascend(self):
        self.room, self.lesson, self.gift = "", "", None
        self.searched = False
        if self.floor == 100:
            self.phase = "ending"
            return
        self.floor += 1
        self.best = max(self.best, self.floor)
        self.phase = "lobby"
        rng = self.rng("doors")
        pool = list(ROOMS)
        if not self.hero.pieces():
            pool.remove("Forge")
        self.rooms = rng.sample(pool, 3)
        if self.floor == 1:
            self.rooms = ["Treasure Room", "Training Chamber", "Ability Chamber"]
        elif self.floor % 3 == 0 and "Sanctuary" not in self.rooms:
            self.rooms[0] = "Sanctuary"

    def prepare(self, special=False):
        h = self.hero
        rng = self.rng("reward" if special else "offer")
        self.gift = loot(h.job, self.floor, rng, special)
        rare = special or rng.random() < RULES.rare_lesson
        pool = JOBS[h.job] if rare else COMMON
        missing = [k for k in pool if k not in known(h)]
        self.lesson = (missing[0] if rare else rng.choice(missing)) if missing else ""

    def offers(self):
        h, item = self.hero, self.gift
        price = 25 + item.rarity * 10
        sale = self.phase == "room" and self.room == "Merchant"
        action = "Store" if item.slot in h.gear else "Equip"
        gear = Choice(item.name, (f"{price}g  " if sale else "") +
                      f"{action}  /  {RARITY[item.rarity]} +{item.power} {item.effect}",
                      not sale or h.gold >= price)
        if self.lesson:
            skill = BOOK[self.lesson]
            ability = Choice(self.lesson, f"{skill.cost}   {skill.note or str(skill.power) + 'x damage'}")
        else:
            ability = Choice("Field kit", "Two red phials & sun salt")
        if self.phase == "reward":
            return [Choice("Full healing", "Restore all health"), ability, gear]
        if self.room == "Merchant":
            choices = [gear] + [Choice(k, f"{cost}g   {effect}", h.gold >= cost)
                                for k, (effect, cost) in SUPPLIES.items()]
        elif self.room == "Forge":
            choices = [Choice("Temper " + k, f"{g.label}   /   {g.cost}g" if g.rank < RULES.upgrade_limit else "At cap",
                              g.rank < RULES.upgrade_limit and h.gold >= g.cost)
                       for k, g in h.gear.items()]
        else:
            choices = {
                "Training Chamber": [Choice("Spar", f"+{self.training} XP"), Choice("Pack salt", "Take sun salt")],
                "Sanctuary": [Choice("Rest", "Restore 45% health"), Choice("Bottle water", "Take a red phial")],
                "Ability Chamber": [ability, Choice("Study", f"+{self.training} XP")],
                "Treasure Room": [gear, Choice("Coin purse", "+32 gold")],
                "Library": [Choice("Memorise", "Keep fragment & gain XP"), Choice("Sell page", "+24 gold")],
                "Special Event Room": [Choice("Guide across", "Gain trust & a red phial"), Choice("Sell lantern", "+45 gold")],
            }[self.room]
        return choices + [Choice("Leave", "Return without a purchase")]

    @property
    def training(self):
        return 55 + self.floor

    def choices(self, view="main") -> list[Choice]:
        h = self.hero
        if view == "stats":
            return [Choice(k, f"{h.stat(i)}   /   {EXPLANATIONS[i]}", h.points > 0 and self.phase == "lobby")
                    for i, k in enumerate(ATTRIBUTES)]
        if view == "bag":
            foe = self.foe
            return [Choice(k, f"x{h.bag.get(k, 0)}   {effect}", self.phase in ("battle", "lobby")
                           and not combat.locked(h, foe, k)) for k, (effect, _) in SUPPLIES.items()]
        if view != "main":
            return []
        if self.phase == "challenge":
            return [Choice("Begin duel", "Real-time combat")]
        if self.phase == "aftermath":
            return [Choice("Take the shard", "+45 gold and sun salt"),
                    Choice("Let it go", "Heal 30% and gain a red phial")]
        if self.phase == "arrival":
            return [Choice(k, v) for k, v in MOTIVES.items()]
        if self.phase == "fallen":
            return [Choice("Return", "Keep allocated attributes"),
                    Choice("Reconsider", "Refund all manual points")]
        if self.phase == "lobby":
            hint = "Your reflection moves" if self.floor == self.next_duel else BOSSES.get(self.floor, ("Fight to ascend",))[0]
            choices = [Choice("Battle Room", hint)]
            if not self.searched:
                choices.append(Choice("Speak to Mira" if self.meeting else "Investigate", "Free exploration"))
            if not self.room:
                choices.extend(Choice(k, ROOMS[k]) for k in self.rooms)
            return choices
        if self.phase == "event":
            if self.meeting:
                return [Choice("Help Mira", "Gain trust & a red phial"), Choice("Take payment", "+25 gold")]
            if self.floor == 7:
                return [Choice("Tie a bell", "Hear the copy approach"), Choice("Study its tracks", "Open with a mark")]
            if self.region in self.memories:
                _, assist, trade = TRACES[self.region]
                return [Choice(assist, "Restore 5% health"), Choice(trade, "+12 gold")]
            return [Choice("Keep memory", "Record fragment & gain XP"), Choice("Scavenge", "+12 gold")]
        if self.phase in ("room", "reward"):
            return self.offers()
        if self.phase == "battle":
            result = []
            for key in known(h):
                skill = BOOK[key]
                lock = combat.locked(h, self.foe, key)
                hit = combat.estimate(h, self.foe, skill)
                hint = f"{skill.cost}  " + (f"{hit} dmg  " if hit else "") + skill.note
                result.append(Choice(key, lock or hint, not lock))
            return result
        return []

    def act(self, key: str, view="main"):
        if not any(c.key == key and c.enabled for c in self.choices(view)):
            raise ValueError(f"Unavailable action: {key}")
        h = self.hero
        if self.phase == "challenge":
            self.duel = Duel.start(h, self.seed + self.floor + self.resets*101, self.duels_won)
            if not self.duels_won:
                self.duel.fighters[0].hp = max(h.hp, h.health//2)
            if self.omen == "Tie a bell":
                self.duel.think += 100
            elif self.omen:
                self.duel.fighters[0].marked = True
            self.phase = "duel"
        elif self.phase == "aftermath":
            if key == "Take the shard":
                h.gold += 45
                h.give("Sun salt")
            else:
                h.heal(round(.30*h.health))
                h.give("Red phial")
            self.record(key + "   /   The mirror falls silent.")
            if self.floor in BOSSES:
                self.start_battle()
                self.foe.riposte = True
            else:
                self.victory("Remnant")
        elif view == "stats":
            h.allocate(key)
            self.record(f"{key} increased to {h.stat(ATTRIBUTES.index(key))}.")
        elif self.phase == "battle":
            self.fight(key)
        elif view == "bag":
            combat.use(h, None, key)
            self.record(f"Used {key}.")
        elif self.phase in ("arrival", "fallen"):
            if key == "Reconsider":
                h.points += sum(h.spent)
                h.spent = [0] * len(ATTRIBUTES)
                h.hp = h.health
                h.restore()
            if not self.motive:
                self.motive = key
            self.record("You cross the threshold. " + self.motive + ".")
            self.ascend()
        elif self.phase == "lobby":
            if key == "Battle Room":
                if self.floor == self.next_duel and self.floor not in (50, 100):
                    self.phase = "challenge"
                    warning = {"Tie a bell":"The bell rings. Your reflection hesitates.",
                               "Study its tracks":"You know its footing. Your first hit deals 60% extra."}
                    self.record(warning.get(self.omen,"The doors have gone. Something has taken your shape."))
                else:
                    self.start_battle()
            elif key in self.rooms:
                self.room, self.phase = key, "room"
                self.prepare()
            else:
                self.searched, self.phase = True, "event"
        else:
            self.accept(key)
            if self.phase == "reward":
                self.ascend()
            else:
                self.phase = "lobby"

    def accept(self, key):
        h = self.hero
        note = key
        if key in ("Tie a bell", "Study its tracks"):
            self.omen = key
        elif key == TRACES[self.region][1]:
            note += f"  +{h.heal(round(.05 * h.health))} HP"
        elif key == TRACES[self.region][2]:
            h.gold += 12
            note += "  +12 gold"
        elif key in ("Full healing", "Rest"):
            note += f"  +{h.heal(h.health if key == 'Full healing' else round(.45 * h.health))} HP"
        elif key in ("Study", "Spar", "Memorise", "Keep memory"):
            if key in ("Memorise", "Keep memory") and self.region not in self.memories:
                self.memories.append(self.region)
                note += "  /  Fragment kept"
            xp = self.training if key != "Keep memory" else 12
            h.earn(xp)
            h.restore()
            note += f"  +{xp} XP"
        elif key in ("Help Mira", "Guide across", "Bottle water"):
            h.give("Red phial")
            note += "  /  Red phial"
            if key != "Bottle water":
                self.favours += 1
                if self.favours % 3 == 0:
                    h.give("Red phial")
                    h.give("Sun salt")
                    note += "  /  Bonus phial & salt"
        elif key in ("Coin purse", "Sell page", "Sell lantern", "Take payment", "Scavenge"):
            gold = {"Coin purse": 32, "Sell page": 24, "Sell lantern": 45, "Take payment": 25, "Scavenge": 12}[key]
            h.gold += gold
            note += f"  +{gold} gold"
        elif key.startswith("Temper "):
            piece = h.gear[key.split()[1]]
            h.gold -= piece.cost
            piece.rank += 1
            note = "Tempered " + piece.label
        elif key in SUPPLIES:
            h.gold -= SUPPLIES[key][1]
            h.give(key)
        elif key in ("Field kit", "Pack salt"):
            h.give("Sun salt")
            if key == "Field kit":
                h.give("Red phial")
                h.give("Red phial")
        elif key == self.lesson:
            h.skills.append(key)
            note = "Learned " + key
        elif self.gift and key == self.gift.name:
            if self.phase == "room" and self.room == "Merchant":
                h.gold -= 25 + self.gift.rarity * 10
            note = h.carry(self.gift) + key
            self.gift = None
        self.record(note)

    def start_battle(self):
        self.foe = encounter(self.floor, self.region, self.resets, self.rng("enemy"))
        self.phase = "battle"
        self.record(f"Floor {self.floor}   /   {self.foe.name} enters.")
        if self.floor in (50, 100) and len(self.memories) >= (3 if self.floor == 50 else 6):
            self.foe.riposte = True
            self.record("Your memories hold. The first hit gains 45% power.")

    def step_duel(self, keys):
        if self.phase != "duel":
            raise ValueError("Outside duel")
        duel = self.duel
        duel.step(self.hero, keys)
        player, opponent = duel.fighters
        if player.hp and opponent.hp:
            return duel.cue
        self.duel = None
        if not player.hp:
            if self.duels_won:
                self.defeat("your Remnant")
            else:
                self.phase = "challenge"
                self.record("The glass mends. Retry freely. Block just before impact to parry.")
            return "fall"
        self.duels_won += 1
        self.remnant_move = opponent.last or "your stance"
        self.omen = ""
        self.hero.hp = player.hp
        self.hero.restore()
        self.phase = "aftermath"
        self.record(f"Remnant shattered   /   Floor {self.floor}")
        self.schedule()
        return "rise"

    def fight(self, key):
        h, foe = self.hero, self.foe
        result = combat.resolve(h, foe, key, self.rng(f"turn{foe.turn}"))
        self.record(result)
        if not h.hp:
            self.defeat(foe.name)
        elif not foe.hp:
            self.victory(foe.name)

    def defeat(self, name):
        self.record(f"Fell to {name} on Floor {self.floor}.")
        self.last, self.floor = self.floor, 0
        self.resets += 1
        self.hero = self.hero.reborn()
        self.favours = 0
        self.omen = ""
        self.phase, self.room, self.rooms = "fallen", "", []
        self.foe, self.gift, self.lesson = None, None, ""
        self.schedule()

    def victory(self, name):
        h = self.hero
        self.foe = None
        boss = self.floor in BOSSES
        xp = (80 + self.floor) * (2 if boss else 1)
        amount = 26 if boss else 9 + self.floor // 10
        h.gold += amount
        h.earn(xp)
        h.restore()
        self.record(f"{name} defeated   /   +{xp} XP   +{amount} gold")
        if boss:
            self.phase = "reward"
            self.prepare(True)
        else:
            h.heal(round(h.health * RULES.recovery))
            self.ascend()
