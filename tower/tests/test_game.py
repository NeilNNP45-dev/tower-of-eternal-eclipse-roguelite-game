import json
from copy import deepcopy
from pathlib import Path
import random
from tempfile import NamedTemporaryFile
import unittest
from unittest.mock import patch

from tower.gameplay import combat, storage
from tower.characters.abilities import JOBS, known
from tower.gameplay.balance import CLASSES, RULES
from tower.characters.enemies import BOSSES, encounter
from tower.characters.hero import Hero
from tower.gameplay.items import Gear, SUPPLIES
from tower.gameplay.run import Run
from tower.simulate import decide, simulate, play_duel
from tower.gameplay.world import ROOMS, region_at


def lobby(floor=1, job="Knight"):
    r = Run.new("Neil", job, 25)
    r.floor = floor - 1
    r.ascend()
    return r


def battle(floor=1, job="Knight"):
    r = lobby(floor, job)
    r.act("Battle Room")
    return r


class GameTests(unittest.TestCase):
    def test_growth_and_attributes(self):
        for job, (_, growth) in CLASSES.items():
            h = Run.new("  ", job, 0).hero
            self.assertEqual(h.name, "Ash")
            base = [h.stat(i) for i in range(5)]
            h.earn(h.needed)
            self.assertEqual(h.level, 2)
            self.assertEqual([h.stat(i)-base[i] for i in range(5)], list(growth))
            before = h.power(True)
            h.allocate("Focus")
            self.assertEqual(h.power(True), before + 2)
            h.allocate("Guard")
            self.assertRaises(ValueError, h.allocate, "Guard")
            h.earn(10**7)
            self.assertEqual((h.level, h.xp), (RULES.level_cap, 0))

    def test_invalid_actions_do_not_mutate(self):
        r = lobby()
        for key, view in [("Strike", "main"), ("Flee", "main"), ("Might", "stats"),
                          ("Red phial", "bag"), ("Battle Room", "wrong")]:
            before = deepcopy(r)
            self.assertRaises(ValueError, r.act, key, view)
            self.assertEqual(r, before)

    def test_depletion_recovery_and_cooldown(self):
        r = battle(15)
        h = r.hero
        h.stamina = h.mana = 0
        self.assertRaises(ValueError, r.act, "Heavy blow")
        self.assertRaises(ValueError, r.act, "Spark")
        r.act("Brace")
        self.assertGreater(h.mana, 0)
        r.act("Heavy blow")
        self.assertTrue(combat.locked(h, r.foe, "Heavy blow"))
        r.act("Strike")
        self.assertNotIn("Heavy blow", r.foe.cooldowns)
        self.assertEqual(r.foe.turn, 3)

    def test_phials_and_salt(self):
        r = battle(5)
        for k in SUPPLIES:
            r.hero.give(k)
        r.hero.mana = 0
        r.act("Blue phial", "bag")
        self.assertEqual(r.hero.mana, r.hero.pool)
        self.assertEqual(r.foe.turn, 1)
        r.act("Sun salt", "bag")
        self.assertEqual(r.foe.salt, 2)
        r.act("Strike")
        self.assertEqual(r.foe.salt, 1)
        self.assertRaises(ValueError, r.act, "Sun salt", "bag")

    def test_original_boss_identities(self):
        r = battle(5)
        r.act("Strike")
        hp = r.hero.hp
        r.act("Strike")
        self.assertGreater(r.hero.hp, hp)
        self.assertTrue(r.foe.sealed)
        self.assertRaises(ValueError, r.act, "Heavy blow")
        r.act("Strike")
        self.assertFalse(r.foe.sealed)
        r = battle(35)
        r.act("Strike")
        self.assertEqual(r.hero.hp, r.hero.health)
        self.assertIn("guaranteed crit", combat.forecast(r.hero, r.foe))
        r.act("Strike")
        self.assertLess(r.hero.hp, r.hero.health)
        # No random rolls on replies, including the Lich.
        r = battle(20)
        harm = combat.incoming(r.hero, r.foe, "Cinder")
        r.act("Strike")
        self.assertEqual(r.hero.health-r.hero.hp, harm)
        self.assertEqual(r.foe.intent, "Inferno")

    def test_one_room_and_auto_advance(self):
        r = lobby()
        r.act("Speak to Mira")
        r.act("Help Mira")
        self.assertEqual(r.hero.bag["Red phial"], 1)
        r.act("Treasure Room")
        r.act(r.gift.name)
        self.assertTrue(r.hero.gear)
        self.assertRaises(ValueError, r.act, "Training Chamber")
        self.assertRaises(ValueError, r.act, "Speak to Mira")
        r.act("Battle Room")
        r.foe.hp = 1
        r.act("Heavy blow")
        self.assertEqual((r.phase, r.floor, r.room), ("lobby", 2, ""))
        self.assertEqual(r.hero.stamina, r.hero.endurance)

    def test_all_room_flows(self):
        for room in ROOMS:
            r = lobby(4)
            r.hero.gear["Armour"] = Gear("Armour", "Coat", 1, 4)
            r.hero.gold = 500
            r.rooms = [room]
            r.act(room)
            for c in r.choices():
                branch = deepcopy(r)
                branch.act(c.key)
                self.assertEqual(branch.phase, "lobby")
                self.assertEqual([o.key for o in branch.choices()], ["Battle Room", "Investigate"])

    def test_forge_limits(self):
        r = lobby()
        g = Gear("Weapon", "Knife", 1, 5)
        r.hero.gear[g.slot] = g
        r.rooms = ["Forge"]
        r.act("Forge")
        self.assertRaises(ValueError, r.act, "Temper Weapon")
        r.hero.gold = g.cost
        r.act("Temper Weapon")
        self.assertEqual((r.hero.gold, g.rank), (0, 1))
        g.rank = RULES.upgrade_limit
        r.hero.gold = 10000
        r.ascend()
        r.rooms = ["Forge"]
        r.act("Forge")
        self.assertRaises(ValueError, r.act, "Temper Weapon")

    def test_single_reward_no_free_heal(self):
        for job in CLASSES:
            r = battle(5, job)
            r.foe.hp = 1
            r.hero.hp = 10
            r.act("Strike")
            self.assertEqual((r.hero.hp, r.phase), (10, "reward"))
            lesson = r.lesson
            self.assertIn(lesson, JOBS[job])
            r.act(lesson)
            self.assertIn(lesson, known(r.hero))
            self.assertEqual((r.floor, r.hero.hp), (6, 10))
            self.assertRaises(ValueError, r.act, "Full healing")

    def test_reset_and_memory(self):
        r = lobby(2)
        r.hero.earn(200)
        r.act("Vitality", "stats")
        r.hero.gold = 40
        r.hero.gear["Armour"] = Gear("Armour", "Coat", 1, 12)
        r.hero.give("Red phial")
        r.act("Investigate")
        r.act("Keep memory")
        level = r.hero.level
        r.act("Battle Room")
        r.hero.hp = 1
        r.act("Strike")
        self.assertEqual((r.floor, r.resets, r.phase), (0, 1, "fallen"))
        self.assertEqual(r.hero.level, level)
        self.assertEqual((r.hero.gold, r.hero.gear, r.hero.bag), (0, {}, {}))
        self.assertEqual(r.memories, [0])
        r.act("Reconsider")
        self.assertEqual(sum(r.hero.spent), 0)
        self.assertEqual(r.hero.points, (level-1) * RULES.points)

    def test_boss_schedule_and_scaling(self):
        self.assertEqual(sorted(BOSSES), list(range(5, 101, 5)))
        for floor in (50, 100):
            a, b, c = [encounter(floor, region_at(floor), n, random.Random(5)) for n in (0, 1, 2000)]
            self.assertTrue(a.health < b.health < c.health)
            self.assertTrue(a.power < b.power < c.power < a.power * 1.51)

    def test_fragments_open_alternate_choices_and_empower_first_hit(self):
        r = lobby(3)
        r.memories = [0]
        r.act("Investigate")
        r.act("Take the bell")
        self.assertEqual(r.hero.gold, 12)
        for floor, count in [(50, 3), (100, 6)]:
            r = lobby(floor)
            r.memories = list(range(count))
            r.act("Battle Room")
            self.assertTrue(r.foe.riposte)
            r.act("Strike")
            self.assertFalse(r.foe.riposte)

    def test_all_classes_reach_ending(self):
        for job in CLASSES:
            r, _, moves = simulate(job, 0)
            self.assertEqual((r.phase, r.floor), ("ending", 100))
            self.assertGreater(sum(moves.values()), 100)
            self.assertEqual(r.choices(), [])


class StorageTests(unittest.TestCase):
    def setUp(self):
        with NamedTemporaryFile(dir=Path.cwd(), delete=False) as file:
            self.path = Path(file.name)
        self.addCleanup(self.path.unlink, missing_ok=True)

    def test_interrupted_write_and_sync_keep_original_and_remove_temp(self):
        self.path.write_bytes(b"existing save")
        pending = []

        def temporary(*args, **kwargs):
            f = NamedTemporaryFile(*args, **kwargs)
            pending.append(Path(f.name))
            if failure == "write":
                def fail_write(data):
                    raise OSError("Full disk")
                f.write = fail_write
            return f

        for failure in ("write", "sync", "replace"):
            with self.subTest(failure=failure), patch.object(storage, "NamedTemporaryFile", temporary), \
                    patch.object(storage.os, "fsync", side_effect=OSError() if failure == "sync" else None), \
                    patch.object(storage.os, "replace", side_effect=OSError()):
                self.assertRaises(OSError, storage.save, battle(), self.path)
                self.assertEqual(self.path.read_bytes(), b"existing save")
                self.assertFalse(pending[-1].exists())

    def test_unconfirmed_new_file_is_not_overwritten(self):
        self.path.write_bytes(b"another window saved")
        self.assertRaises(FileExistsError, storage.start_journey, battle(), self.path, replacing=False)
        self.assertEqual(self.path.read_bytes(), b"another window saved")

    def test_midfight_replay(self):
        r = battle(35, "Archer")
        r.act("Pinning shot")
        storage.save(r, self.path)
        other = storage.load(self.path)
        self.assertEqual(r, other)
        for _ in range(12):
            r.act(*decide(r))
            other.act(*decide(other))
            self.assertEqual(r, other)

    def test_malformed_and_future_saves(self):
        for data in ["{", "null", '{"version":2}', '{"version":1,"run":{}}']:
            self.path.write_text(data)
            self.assertRaises(ValueError, storage.load, self.path)
            self.assertEqual(self.path.read_text(), data)
        storage.save(battle(), self.path)
        data = json.loads(self.path.read_text())
        data["run"]["foe"]["style"] = "missing"
        self.path.write_text(json.dumps(data))
        self.assertRaises(ValueError, storage.load, self.path)

    def test_repeatable_saves_through_full_climb(self):
        r = Run.new("Ash", "Knight", 12)
        phases = set()
        while r.phase != "ending":
            if r.phase not in phases or r.floor % 10 == 0:
                storage.save(r, self.path)
                self.assertEqual(storage.load(self.path), r)
                phases.add(r.phase)
            if r.duel:
                play_duel(r)
            else:
                r.act(*decide(r))
        self.assertTrue({"battle", "room", "event", "reward"} <= phases)
