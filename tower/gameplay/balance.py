"""Provisional tuning values. Percentages are fractions."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    retention: float = 1.0
    level_cap: int = 60
    points: int = 2
    xp_base: int = 90
    xp_step: int = 15
    upgrade_limit: int = 4
    forge_price: int = 18
    reset_bonus: float = .50
    reset_half: int = 6
    recovery: float = .04
    stamina_regen: int = 4
    mana_regen: int = 3
    guard_scale: int = 45
    crit_cap: float = .55
    power_per_floor: float = .95
    health_per_floor: float = 10.4
    boss_hp: float = 2.15
    boss_power: float = 1.48
    rare_lesson: float = .06


RULES = Rules()
ATTRIBUTES = ("Vitality", "Might", "Focus", "Guard", "Agility")
EXPLANATIONS = ("+6 health, +1 stamina", "+2 physical power", "+2 magic, +2 mana",
                "Reduces incoming damage", "Raises critical chance")
# Starting attributes, then automatic increases per level.
CLASSES = {
    "Knight": ((12, 7, 4, 9, 4), (2, 1, 0, 1, 0)),
    "Archer": ((8, 9, 4, 4, 11), (1, 1, 0, 0, 2)),
    "Mage": ((7, 4, 12, 5, 6), (1, 0, 2, 1, 0)),
}
PASSIVES = {"Knight": "Steel oath   /   10% less damage",
            "Archer": "Keen eye   /   +8% critical chance",
            "Mage": "Deep well   /   20% more mana"}
