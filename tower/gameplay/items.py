"""Equipment, spare gear and stackable supplies."""
from dataclasses import dataclass
from .balance import RULES

RARITY = ("Common", "Uncommon", "Rare", "Epic", "Legendary", "Unique")
SLOTS = ("Weapon", "Armour", "Accessory")
NAMES = {
    "Knight": ("Iron shard", "Briar sword", "Sunken blade", "Vigil", "Dawn cleaver", "First Oath"),
    "Archer": ("Yew bow", "Thorn bow", "Ivory recurve", "Shrike", "Star string", "Last Flight"),
    "Mage": ("Ash wand", "Cinder rod", "Glass sceptre", "Winter sun", "Dusk staff", "Lichlight"),
    "Armour": ("Linen wrap", "Scale vest", "Moon mail", "Quiet steel", "Sun plate", "Lost Mantle"),
    "Accessory": ("Tin ring", "Amber eye", "Bone charm", "Star dial", "Gilt seal", "Eclipse Key"),
}
SUPPLIES = {"Red phial": ("Restore 42% health", 18), "Blue phial": ("Refill mana", 9),
            "Green phial": ("Refill stamina", 9), "Sun salt": ("+50% on next two hits", 16)}


@dataclass
class Gear:
    slot: str
    name: str
    rarity: int
    base: int
    rank: int = 0

    @property
    def power(self):
        return self.base + self.rank * (3 if self.slot == "Weapon" else 2)

    @property
    def cost(self):
        return RULES.forge_price * (1 + self.rank) + 4 * self.rarity

    @property
    def label(self):
        return self.name + (f" +{self.rank}" if self.rank else "")

    @property
    def effect(self):
        return {"Weapon": "power", "Armour": "guard", "Accessory": "agility"}[self.slot]


def loot(job, floor, rng, special=False):
    slot = rng.choice(SLOTS)
    tier = min(4, floor // 30 + rng.choices([0, 1, 2], [5, 3, 1])[0])
    if special:
        tier = min(5, 2 + floor // 30)
    name = NAMES[job if slot == "Weapon" else slot][tier]
    return Gear(slot, name, tier, 3 + tier * 3 + floor // (3 if slot == "Weapon" else 6))
