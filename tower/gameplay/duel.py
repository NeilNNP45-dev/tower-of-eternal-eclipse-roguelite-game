"""Shadow Duel simulation. One step is 1/60 second. No rendering or wall clock."""
from dataclasses import dataclass, field
from random import Random

from ..characters.abilities import BOOK, known
from ..characters.hero import Hero

FPS = 60
WALK = {"Knight": 4.6, "Archer": 6.0, "Mage": 5.1}


@dataclass(frozen=True)
class Move:
    windup: int
    length: int
    reach: int
    power: float
    stamina: int = 0
    mana: int = 0
    shot: bool = False


MOVES = {
    "Jab": Move(6, 19, 144, .85),
    "Cross": Move(6, 19, 156, .98),
    "Heavy": Move(17, 39, 173, 1.85, 9),
    "Lunge": Move(12, 31, 168, 1.25, 7),
    "Sweep": Move(12, 34, 171, 1.28, 6),
    "Flying kick": Move(7, 25, 185, 1.55, 5),
    "Finisher": Move(10, 37, 192, 2.65, 8),
    "Volley": Move(14, 37, 0, 1.04, 8, shot=True),
    "Spark": Move(18, 44, 0, 1.48, mana=9, shot=True),
}


def move_for(key):
    if key in MOVES:
        return MOVES[key]
    s = BOOK[key]
    ranged = key in ("Pinning shot", "Gold fletching", "Hollow's Bargain", "Hunter's moon") or s.magic
    return Move(18, 42, 185, s.power, s.stamina, s.mana, ranged)


@dataclass
class Fighter:
    x: float
    facing: int
    hp: int
    stamina: float
    mana: float
    y: float = 0
    vy: float = 0
    move: str = ""
    age: int = 0
    stun: int = 0
    dodge: int = 0
    roll_dir: int = 0
    guard: int = 0
    ward: int = 0
    crouch: bool = False
    stride: float = 0
    walking: bool = False
    chain: int = 0
    chain_time: int = 0
    selected: int = 0
    cooldown: int = 0
    marked: bool = False
    flash: int = 0
    caption: str = ""
    caption_time: int = 0
    last: str = ""

    def say(self, text):
        self.caption, self.caption_time = text, 40


@dataclass
class Shot:
    source: int
    x: float
    y: float
    speed: float
    move: str


@dataclass
class Duel:
    seed: int
    difficulty: int
    fighters: list[Fighter]
    skills: list[str]
    shots: list[Shot] = field(default_factory=list)
    tick: int = 0
    think: int = 65
    ai_order: str = ""
    buffer: str = ""
    buffer_time: int = 0
    freeze: int = 0
    cue: str = ""

    @classmethod
    def start(cls, hero: Hero, seed: int, wins: int):
        fighters = [Fighter(300, 1, hero.hp, hero.stamina, hero.mana),
                    Fighter(980, -1, round(hero.health * min(.95, .60 + wins*.07)),
                            hero.stamina, hero.mana)]
        # Both combatants share this exact list, including chamber techniques.
        return cls(seed, min(wins, 5), fighters, known(hero)[4:])

    def ai(self):
        player, enemy = self.fighters
        distance = abs(player.x - enemy.x)
        forward = "a" if enemy.x > player.x else "d"
        # Experienced echoes sometimes duck a distant projectile with time to react.
        if self.difficulty and not (enemy.move or enemy.y or enemy.stun):
            for shot in self.shots:
                if shot.source == 0 and 170 < (enemy.x-shot.x)*(1 if shot.speed>0 else -1) <= 183:
                    if Random(self.seed-self.tick).random() < .1*self.difficulty:
                        self.think, self.ai_order = 19, "s"
                        return {"s"}
        self.think -= 1
        if self.think <= 0:
            rng = Random(self.seed + self.tick)
            enemy.selected = rng.randrange(len(self.skills))
            if distance > 310:
                options = [forward, forward, forward, "l", "u", "i"]
            elif distance > 166:
                options = [forward, forward + "j", "l", "i", "w" + forward]
            elif enemy.y > 0:
                options = ["k", forward]
            else:
                options = ["j", "k", "sk", "i", "b", "j", "k"]
                if self.difficulty and (player.move or self.shots):
                    options += ["b", " ", "b"]
            self.ai_order = rng.choice(options)
            self.think = rng.randint(26, 44) - self.difficulty*2
            return set(self.ai_order)
        return set(self.ai_order) & set("adsb")

    def step(self, hero: Hero, keys: set[str]):
        """Movement and guard are held. W, space, Q/E and attacks are press edges."""
        self.cue = ""
        player, enemy = self.fighters
        if not player.hp or not enemy.hp:
            return
        for key in "ijklu ":
            if key in keys:
                self.buffer, self.buffer_time = key, 11
                break
        if "q" in keys or "e" in keys:
            player.selected = (player.selected + (1 if "e" in keys else -1)) % len(self.skills)
        if self.freeze:
            self.freeze -= 1
            return
        self.tick += 1
        if self.buffer_time:
            keys = keys | {self.buffer}
            self.buffer_time -= 1
        orders = [keys, self.ai()]
        for i, actor in enumerate(self.fighters):
            if actor.hp:
                self.advance(hero, i, orders[i])
        # Keep the feet separated on the ground, but allow jumping over an opponent.
        gap = enemy.x - player.x
        if abs(gap) < 82 and abs(player.y - enemy.y) < 115:
            mid = min(1164, max(116, (enemy.x + player.x)/2))
            offset = 41 if gap >= 0 else -41
            player.x, enemy.x = mid - offset, mid + offset
        for shot in self.shots[:]:
            shot.x += shot.speed
            target = self.fighters[1-shot.source]
            top = target.y + (87 if target.crouch else 178)
            if abs(shot.x-target.x) < 46 and target.y <= shot.y <= top:
                self.hit(hero, shot.source, shot.move)
            elif 0 < shot.x < 1280:
                continue
            self.shots.remove(shot)

    def advance(self, h, i, keys):
        p, other = self.fighters[i], self.fighters[1-i]
        for name in ("cooldown", "ward", "caption_time", "flash", "chain_time"):
            setattr(p, name, max(0, getattr(p, name)-1))
        if not p.chain_time:
            p.chain = 0
        p.stamina = min(h.endurance, p.stamina + (.06 if p.guard else .145))
        p.mana = min(h.pool, p.mana + .065)
        direction = int("d" in keys) - int("a" in keys)
        p.walking = p.crouch = False
        if p.y or p.vy:
            p.y = max(0, p.y + p.vy)
            p.vy = p.vy - .86 if p.y > 0 else 0
        if p.stun:
            p.stun -= 1
            p.guard = 0
            return
        if p.dodge:
            p.dodge -= 1
            p.x = clamp(p.x + p.roll_dir * 11)
            return
        if p.move:
            p.age += 1
            spec = move_for(p.move)
            if p.move in ("Lunge", "Shield rush", "Flying kick") and p.age <= spec.windup:
                p.x = clamp(p.x + p.facing * 8)
            if p.age == spec.windup:
                if spec.shot:
                    self.shots.append(Shot(i, p.x+p.facing*58, p.y+144, p.facing*13, p.move))
                    self.cue = "cast"
                else:
                    self.cue = "swing"
                    gap = (other.x-p.x) * p.facing
                    level = p.y - other.y
                    if -12 <= gap <= spec.reach and -112 <= level <= 144:
                        if p.move != "Sweep" or other.y < 37:
                            self.hit(h, i, p.move)
            if p.age >= spec.length:
                p.move = ""
            return
        p.facing = 1 if other.x >= p.x else -1
        if "b" in keys and not p.y and p.stamina >= 1:
            p.guard += 1
            p.stamina -= .08
            return
        p.guard = 0
        if " " in keys and p.stamina >= 6 and not p.y:
            p.dodge, p.roll_dir = 16, direction or -p.facing
            p.stamina -= 6
            if not i:
                self.buffer_time = 0
            self.cue = "swing"
            return
        if "w" in keys and not p.y:
            p.vy, p.y = 17, 1
        p.crouch = "s" in keys and not p.y
        if direction and not p.crouch:
            p.x = clamp(p.x + direction * WALK[h.job])
            p.stride += .23
            p.walking = True
        if "i" in keys:
            name = self.skills[p.selected]
        elif "u" in keys:
            name = "Spark"
        elif "l" in keys:
            name = "Volley"
        elif "k" in keys:
            name = ("Flying kick" if p.y else "Sweep" if p.crouch else
                    "Finisher" if p.chain == 2 else "Heavy")
        elif "j" in keys:
            name = "Lunge" if direction == p.facing else "Cross" if p.chain == 1 else "Jab"
        else:
            return
        if not i:
            self.buffer_time = 0
        spec = move_for(name)
        if "i" in keys and p.cooldown:
            p.say("Cooling down")
            return
        if p.stamina < spec.stamina or p.mana < spec.mana:
            p.say("Need stamina" if p.stamina < spec.stamina else "Need mana")
            return
        if name == "Lich's Greed":
            cost = int(h.health * .20)
            if p.hp <= cost:
                p.say("Low health")
                return
            p.hp -= cost
        if name in self.skills:
            p.cooldown = 90 + BOOK[name].wait * 28
            if BOOK[name].block:
                p.ward = spec.length
        p.stamina -= spec.stamina
        p.mana -= spec.mana
        p.move, p.last, p.age = name, name, 0
        p.chain = {"Jab": 1, "Cross": 2}.get(name, 0)
        p.chain_time = 51

    def hit(self, h, i, name):
        p, target = self.fighters[i], self.fighters[1-i]
        if target.dodge or not target.hp or not p.hp:
            return
        if 0 < target.guard <= 10:
            p.stun, p.move = 43, ""
            target.say("Parry!")
            target.marked = True
            self.freeze, self.cue = 6, "parry"
            return
        skill = BOOK.get(name)
        magic = bool(skill and skill.magic)
        spec = move_for(name)
        # Scale against the health pool so a late-game duel still has room for combos.
        force = h.power(magic) / (30 + h.level*3)
        damage = h.health * (.045 + min(1.35, force)*.042) * spec.power
        if i:
            damage *= (.69 + .05*self.difficulty) / (1 + h.guard/180)
        else:
            damage *= 1 + h.crit*.25
        effect = skill.effect if skill else ""
        if effect == "risk" and Random(self.seed+self.tick).random() < .25:
            damage /= 9
        if effect == "crit":
            damage *= 1.7
        if p.marked:
            damage *= 1.6
        p.marked = effect == "mark"
        if effect in ("heal", "leech"):
            p.hp = min(h.health, p.hp + round(h.health*(.18 if effect == "heal" else .08)))
        if target.guard:
            damage *= .16
            target.stamina = max(0, target.stamina-4)
        elif target.ward:
            damage *= 1-BOOK[target.last].block
        else:
            target.stun = 14 if name in ("Finisher", "Sweep", "Heavy") else 7
            if target.move and target.age < move_for(target.move).windup:
                target.move = ""
            target.x = clamp(target.x + (1 if target.x > p.x else -1) * (53 if spec.power > 1.5 else 16))
        dealt = round(damage)
        target.hp = max(0, target.hp-dealt)
        target.say(("Block  " if target.guard or target.ward else "") + f"-{dealt}")
        target.flash = 10
        self.freeze = 4 if spec.power > 1.5 else 2
        self.cue = "parry" if target.guard else "hit"


def clamp(x):
    return max(72, min(1208, x))
