"""Ability book shared by the combat system, menus and agents."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    power: float
    stamina: int = 0
    mana: int = 0
    wait: int = 0
    magic: bool = False
    block: float = 0
    effect: str = ""
    note: str = ""

    @property
    def cost(self):
        parts = []
        if self.stamina:
            parts.append(f"{self.stamina} ST")
        if self.mana:
            parts.append(f"{self.mana} MP")
        return " + ".join(parts) or "Free"


BASE = {
    "Strike": Skill(1),
    "Heavy blow": Skill(1.75, 13, 0, 1),
    "Spark": Skill(1.5, 0, 9, 0, True),
    "Brace": Skill(0, block=.85, effect="brace", note="Recover & riposte"),
}
COMMON = {
    "Throw sand": Skill(.7, 6, wait=2, block=.75, note="Block 75%"),
    "Double kick": Skill(2.15, 18, wait=2),
    "Feint": Skill(.9, 5, wait=1, effect="mark", note="Next hit +80%"),
    "Hook": Skill(1.45, 8, wait=1, block=.35, note="Block 35%"),
}
JOBS = {
    "Knight": {
        "Shield rush": Skill(1.35, 8, wait=1, block=.65, note="Block 65%"),
        "Protector's Honour": Skill(1.65, 9, 10, 4, effect="heal", note="Heal 18%"),
        "Bell strike": Skill(2.4, 15, 7, 3, effect="mark", note="Next hit +80%"),
        "Last bastion": Skill(1.8, 12, 8, 2, block=1, note="Block all"),
    },
    "Archer": {
        "Pinning shot": Skill(1.4, 9, wait=1, block=.48, note="Block 48%"),
        "Hollow's Bargain": Skill(3.4, 12, 6, 2, effect="risk", note="25% graze"),
        "Hunter's moon": Skill(1.8, 6, 8, 2, effect="leech", note="Heal 8%"),
        "Gold fletching": Skill(1.6, 15, 5, 2, effect="crit", note="Always critical"),
    },
    "Mage": {
        "Frost veil": Skill(1.3, 0, 11, 1, True, .6, note="Block 60%"),
        "Lich's Greed": Skill(3, 0, 22, 3, True, effect="greed", note="Spend 20% HP"),
        "Black tide": Skill(1.6, 8, 12, 3, True, effect="leech", note="Drain 8% HP"),
        "Starfall": Skill(2.7, 8, 24, 2, True),
    },
}
BOOK = {**BASE, **COMMON}
for roster in JOBS.values():
    BOOK.update(roster)


def known(hero):
    return [*BASE, next(iter(JOBS[hero.job])), *hero.skills]
