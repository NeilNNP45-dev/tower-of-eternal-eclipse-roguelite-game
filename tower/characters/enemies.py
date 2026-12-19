"""Encounters and telegraphed attack patterns. Numbers in the atlas start at zero."""
from dataclasses import dataclass, field

from ..gameplay.balance import RULES

# name, sprite, behaviour, relative vitality
PACKS = [
    [("Slime", 8, "drain", .83), ("Wolf", 9, "rush", .94), ("Bandit", 10, "blade", 1)],
    [("Zombie", 12, "drain", 1), ("Orc", 13, "brute", 1.15), ("Skeleton", 14, "blade", .91)],
    [("Goblin", 17, "rush", .86), ("Ogre", 18, "brute", 1.2), ("Glass spider", 15, "web", .95)],
    [("Rime moth", 11, "frost", .94), ("Bell hound", 9, "rush", 1), ("Watchman", 14, "seal", 1.1)],
    [("Ink thief", 10, "seal", 1), ("Ash reader", 12, "fire", .89), ("Spine weaver", 15, "web", 1.05)],
    [("Dawn eater", 11, "drain", 1.1), ("Last sentry", 14, "fire", 1), ("Pale wolf", 9, "rush", 1.03)],
]
BOSSES = {
    5: ("The Lost Protector", 4, "protector"),
    10: ("Thorn Matriarch", 19, "web"),
    15: ("Warden of Roots", 20, "brute"),
    20: ("The Lich King", 5, "lich"),
    25: ("Ossuary Marshal", 21, "seal"),
    30: ("The Tithe Collector", 22, "drain"),
    35: ("The Hollow Man", 6, "hollow"),
    40: ("Mother of Glass", 15, "frost"),
    45: ("The Blind Huntsman", 23, "rush"),
    50: ("The Forgotten One's Shadow", 7, "shadow"),
    55: ("Keeper of Seconds", 24, "seal"),
    60: ("The Winter Dial", 25, "frost"),
    65: ("The Red Librarian", 26, "fire"),
    70: ("The Bookbinder", 19, "web"),
    75: ("The Nameless Duke", 27, "brute"),
    80: ("The Last Scribe", 28, "drain"),
    85: ("Sunless Seraph", 29, "fire"),
    90: ("Vesper Knight", 30, "rush"),
    95: ("The Empty Crown", 31, "seal"),
    100: ("The Forgotten One", 7, "forgotten"),
}
PATTERNS = {
    "blade": ("Slash", "Cleave", "Slash"),
    "rush": ("Pounce", "Slash", "Slash"),
    "brute": ("Slash", "Wind up", "Crush"),
    "web": ("Entangle", "Cleave", "Slash"),
    "drain": ("Siphon", "Slash", "Cleave"),
    "seal": ("Seal", "Cleave", "Slash"),
    "frost": ("Frost", "Starfall", "Slash"),
    "fire": ("Starfall", "Slash", "Cinder"),
    "protector": ("Cleave", "Mercy", "Slash"),
    "lich": ("Cinder", "Inferno", "Cinder"),
    "hollow": ("Miss", "True shot"),
    "shadow": ("Seal", "Starfall", "Siphon", "Crush"),
    "forgotten": ("Siphon", "Crush", "Seal", "Eclipse", "Frost"),
}
FORCE = {"Slash": 1, "Cleave": 1.7, "Pounce": 1.55, "Crush": 2.55, "Wind up": 0,
         "Entangle": .85, "Siphon": 1, "Seal": 1, "Frost": .86, "Starfall": 1.6,
         "Cinder": 1.4, "Inferno": 2.75, "Mercy": -.78, "Miss": 0, "True shot": 2.6,
         "Eclipse": 2.65}
MAGIC = {"Frost", "Starfall", "Cinder", "Inferno", "Eclipse", "Siphon"}


@dataclass
class Enemy:
    name: str
    sprite: int
    style: str
    health: int
    power: float
    hp: int
    turn: int = 0
    cooldowns: dict[str, int] = field(default_factory=dict)
    sealed: bool = False
    marked: bool = False
    riposte: bool = False
    salt: int = 0
    second: int = 0

    @property
    def intent(self):
        cycle = PATTERNS[self.style]
        if self.second:
            if self.name == "The Tithe Collector":
                cycle = ("Collect", "Siphon", "Slash")
            elif self.name == "Thorn Matriarch":
                cycle = ("Entangle", "Pounce", "Wind up", "Crush")
            return cycle[(self.turn-self.second) % len(cycle)]
        if self.style == "forgotten" and self.hp * 2 <= self.health:
            cycle = ("Eclipse", "Seal", "Siphon")
        return cycle[self.turn % len(cycle)]


def encounter(floor, region, resets, rng):
    hp = 59 + floor * RULES.health_per_floor
    power = 10 + floor * RULES.power_per_floor
    if floor in BOSSES:
        name, sprite, style = BOSSES[floor]
        hp *= RULES.boss_hp
        power *= RULES.boss_power
        if style in ("shadow", "forgotten"):
            scale = 1 + RULES.reset_bonus * resets / (resets + RULES.reset_half)
            hp *= scale * (1.20 if floor == 50 else 1.40)
            power *= scale
        elif style in ("protector", "lich", "hollow"):
            hp *= 1 + .15 * resets / (resets + 5)
    else:
        name, sprite, style, factor = rng.choice(PACKS[region])
        hp *= factor
    return Enemy(name, sprite, style, round(hp), power, round(hp))
