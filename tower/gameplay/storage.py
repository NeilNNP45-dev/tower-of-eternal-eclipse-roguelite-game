"""Atomic local saves. Never read or write the legacy save.json."""
from dataclasses import asdict
import json
from math import isfinite
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import time_ns

from ..characters.abilities import BOOK, COMMON, JOBS, known
from .duel import Duel, Fighter, Shot, MOVES
from .balance import RULES
from ..characters.enemies import Enemy, PATTERNS
from ..characters.hero import Hero
from .items import Gear, SLOTS, SUPPLIES
from .run import Run
from .world import ROOMS

VERSION = 2
SAVE = Path(__file__).resolve().parents[2] / "eclipse-save.json"


def _atomic_write(path, payload):
    pending = None
    try:
        with NamedTemporaryFile("wb", dir=path.parent, delete=False, suffix=".tmp") as temp:
            pending = Path(temp.name)
            temp.write(payload)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(pending, path)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def save(run: Run, path=SAVE):
    payload = json.dumps({"version": VERSION, "run": asdict(run)}, ensure_ascii=False)
    _atomic_write(path, payload.encode("utf-8"))


def start_journey(run, path, *, replacing, restoring=False):
    """Back up only deliberate replacements. Autosaves leave the backup alone."""
    try:
        original = path.read_bytes()
    except FileNotFoundError:
        if replacing:
            raise
    else:
        if not replacing:
            raise FileExistsError("A journey appeared after the title screen loaded.")
        # Never displace the recovery copy with damaged data or during a restore.
        try:
            _decode(original)
        except ValueError:
            damaged = True
        else:
            damaged = False
        backup = path.with_suffix(f".{time_ns()}.bak" if restoring or damaged else ".bak")
        _atomic_write(backup, original)
    save(run, path)


def _valid_duel(d, hero):
    if len(d.fighters) != 2 or d.skills != known(hero)[4:]:
        return False
    if (type(d.seed) is not int or not 0 <= d.difficulty <= 5
            or not all(type(n) is int and n >= 0 for n in
                       (d.tick, d.difficulty, d.think, d.freeze, d.buffer_time))
            or not all(isinstance(s, str) for s in (d.buffer, d.ai_order, d.cue))):
        return False
    pool = set(MOVES) | set(d.skills)
    for p in d.fighters:
        if not all(type(n) is int and n >= 0 for n in
                   (p.selected, p.hp, p.age, p.stun, p.dodge, p.guard, p.ward,
                    p.cooldown, p.chain, p.chain_time, p.flash, p.caption_time)):
            return False
        if (p.selected >= len(d.skills) or not 0 < p.hp <= hero.health
                or not all(isfinite(n) for n in (p.x, p.y, p.vy, p.stamina, p.mana, p.stride))
                or p.facing not in (-1, 1) or p.roll_dir not in (-1, 0, 1)
                or not isinstance(p.caption, str)
                or any(name != "" and name not in pool for name in (p.move, p.last))):
            return False
        # Basic attacks such as Jab are legal last moves, but cannot grant a ward.
        if p.ward and (p.last not in d.skills or not BOOK[p.last].block):
            return False
    return all(type(s.source) is int and s.source in (0, 1) and s.move in pool
               and all(isfinite(n) for n in (s.x, s.y, s.speed)) for s in d.shots)


def valid(run):
    h, f = run.hero, run.foe
    if not all(isinstance(seq, list) for seq in (h.spent, h.skills, run.memories, run.rooms, run.log)):
        return False
    if not all(isinstance(label, str) for label in
               (h.name, h.job, run.phase, run.motive, run.lesson, run.room, *run.log)):
        return False
    if type(run.seed) is not int or type(run.searched) is not bool:
        return False
    phases = {"arrival", "fallen", "lobby", "room", "event", "reward", "battle", "ending",
              "challenge", "duel", "aftermath"}
    numbers = [run.floor, run.resets, run.best, run.last, h.hp, h.stamina, h.mana, h.gold,
               h.level, h.xp, h.points, run.favours, run.next_duel, run.duels_won,
               *h.spent, *h.bag.values()]
    if any(type(v) is not int or v < 0 for v in numbers):
        return False
    if (run.phase not in phases or run.floor > 100 or len(h.spent) != 5 or
            (run.floor == 0) != (run.phase in ("arrival", "fallen")) or
            (run.phase == "ending" and run.floor != 100) or
            (run.phase == "battle") != bool(f) or (run.phase == "duel") != bool(run.duel) or
            (run.phase == "room" and run.room not in ROOMS) or
            (run.phase in ("room", "reward") and not run.gift)):
        return False
    if f and (any(type(n) is not int or n < 0 for n in
                  (f.turn, f.salt, f.sprite, f.hp, f.health, *f.cooldowns.values()))
              or not isinstance(f.name, str) or f.style not in PATTERNS
              or not 0 < f.hp <= f.health or not 0 <= f.sprite < 32
              or not f.cooldowns.keys() <= BOOK.keys() or not isfinite(f.power) or f.power <= 0):
        return False
    if run.duel and not _valid_duel(run.duel, h):
        return False
    for g in [*h.pieces(), run.gift]:
        if g and (any(type(n) is not int for n in (g.rank, g.rarity, g.base))
                  or g.slot not in SLOTS or not 0 <= g.rank <= RULES.upgrade_limit or
                  not 0 <= g.rarity < 6 or g.base <= 0 or not isinstance(g.name, str)):
            return False
    return (1 <= h.level <= RULES.level_cap and 0 < h.hp <= h.health
            and h.mana <= h.pool and h.stamina <= h.endurance and isinstance(h.name, str)
            and h.bag.keys() <= SUPPLIES.keys() and h.gear.keys() <= set(SLOTS)
            and len(h.skills) == len(set(h.skills))
            and set(h.skills) <= (JOBS[h.job].keys() | COMMON.keys())
            and (not run.lesson or run.lesson in BOOK)
            and len(run.rooms) <= 3 and set(run.rooms) <= ROOMS.keys()
            and set(run.memories) <= set(range(6)))


def load(path=SAVE) -> Run:
    return _decode(path.read_bytes())


def _decode(payload) -> Run:
    try:
        data = json.loads(payload.decode("utf-8"))
        if data["version"] not in (1, VERSION):
            raise ValueError("Unsupported version")
        state = data["run"]
        h = Hero(**state["hero"])
        h.gear = {k: Gear(**v) for k, v in h.gear.items()}
        h.reserve = [Gear(**v) for v in h.reserve]
        state["hero"] = h
        if state["gift"] is not None:
            state["gift"] = Gear(**state["gift"])
        if state["foe"] is not None:
            state["foe"] = Enemy(**state["foe"])
        if state.get("duel") is not None:
            duel = Duel(**state["duel"])
            duel.fighters = [Fighter(**v) for v in duel.fighters]
            duel.shots = [Shot(**v) for v in duel.shots]
            state["duel"] = duel
        run = Run(**state)
        if data["version"] == 1:
            run.schedule()
        if not valid(run):
            raise ValueError("Invalid game data")
        run.choices()
        return run
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError("Save damaged or incompatible. Original file retained.") from exc
