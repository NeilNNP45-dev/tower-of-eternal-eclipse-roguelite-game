"""Class progression. Level growth is calculated, never replayed."""
from dataclasses import dataclass, field

from ..gameplay.balance import ATTRIBUTES, CLASSES, RULES
from ..gameplay.items import Gear


@dataclass
class Hero:
    name: str
    job: str
    level: int = 1
    xp: int = 0
    points: int = 0
    spent: list[int] = field(default_factory=lambda: [0] * 5)
    hp: int = 0
    stamina: int = 0
    mana: int = 0
    gold: int = 0
    bag: dict[str, int] = field(default_factory=dict)
    gear: dict[str, Gear] = field(default_factory=dict)
    reserve: list[Gear] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)

    def carry(self, piece):
        if piece.slot in self.gear:
            self.reserve.append(piece)
            return "Stored "
        self.gear[piece.slot] = piece
        return "Equipped "

    def pieces(self):
        return [*self.gear.values(), *self.reserve]

    def swap(self, index):
        piece = self.pieces()[index]
        if index < len(self.gear):
            self.reserve.append(self.gear.pop(piece.slot))
        else:
            self.reserve.pop(index - len(self.gear))
            old = self.gear.get(piece.slot)
            if old:
                self.reserve.append(old)
            self.gear[piece.slot] = piece

    def bonus(self, slot):
        return self.gear[slot].power if slot in self.gear else 0

    def stat(self, i):
        base, growth = CLASSES[self.job]
        return base[i] + (self.level - 1) * growth[i] + self.spent[i]

    @property
    def health(self):
        return 68 + 6 * self.stat(0)

    @property
    def endurance(self):
        return 18 + self.stat(0)

    @property
    def pool(self):
        return int((12 + 2 * self.stat(2)) * (1.2 if self.job == "Mage" else 1))

    @property
    def guard(self):
        return self.stat(3) + self.bonus("Armour")

    @property
    def crit(self):
        agility = self.stat(4) + self.bonus("Accessory")
        return min(RULES.crit_cap, .04 + agility / (agility + 90) * .72 + .08 * (self.job == "Archer"))

    def power(self, magic):
        return 6 + 2 * self.stat(2 if magic else 1) + self.bonus("Weapon")

    def restore(self):
        self.stamina, self.mana = self.endurance, self.pool

    def heal(self, amount):
        old = self.hp
        self.hp = min(self.health, old + amount)
        return self.hp - old

    def give(self, item):
        self.bag[item] = self.bag.get(item, 0) + 1

    @property
    def needed(self):
        return RULES.xp_base + RULES.xp_step * (self.level - 1)

    def earn(self, amount):
        self.xp += amount
        while self.level < RULES.level_cap and self.xp >= self.needed:
            self.xp -= self.needed
            self.level += 1
            self.points += RULES.points
        if self.level == RULES.level_cap:
            self.xp = 0

    def allocate(self, attribute):
        if not self.points:
            raise ValueError("No points left")
        self.spent[ATTRIBUTES.index(attribute)] += 1
        self.points -= 1
        self.restore()

    def reborn(self):
        level = 1 + int((self.level - 1) * RULES.retention)
        hero = Hero(self.name, self.job, level)
        if level == self.level:
            hero.spent, hero.points, hero.xp = self.spent.copy(), self.points, self.xp
        else:
            hero.points = (level - 1) * RULES.points
        hero.heal(hero.health)
        hero.restore()
        return hero
