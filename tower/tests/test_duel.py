"""Regression tests for real-time combat, progression and equipment."""
from dataclasses import asdict
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import unittest

from tower.gameplay import storage
from tower.characters.abilities import JOBS, known
from tower.gameplay.balance import CLASSES, RULES
from tower.gameplay.duel import Duel, Shot
from tower.gameplay.items import Gear
from tower.gameplay.run import Run
from tower.simulate import play_duel


def mirror(job="Knight", floor=13):
    r = Run.new("Ash", job, 5)
    r.phase = "lobby"
    r.next_duel = r.floor = floor
    r.act("Battle Room")
    r.act("Begin duel")
    return r


class DuelTests(unittest.TestCase):
    def setUp(self):
        self.r = mirror()
        self.d = self.r.duel
        self.p, self.e = self.d.fighters
        self.d.think = 1000

    def tick(self, keys="", count=1):
        for _ in range(count):
            self.r.step_duel(set(keys))

    def test_schedule(self):
        starts = set()
        for seed in range(100):
            run = Run.new("N", "Archer", seed)
            self.assertIn(run.next_duel, range(11,21))
            starts.add(run.next_duel)
            while run.next_duel <= 100:
                self.assertNotIn(run.next_duel, (50,100))
                run.floor = run.next_duel
                run.schedule()
                if run.next_duel <= 100:
                    self.assertIn(run.next_duel-run.floor, range(10,20))
        self.assertEqual(len(starts),10)

    def test_remnant_health_stops_scaling_after_five_wins(self):
        hero = self.r.hero
        for wins in (5, 6, 20):
            duel = Duel.start(hero, 5, wins)
            self.assertEqual(duel.fighters[1].hp, round(.95 * hero.health))
            self.assertEqual(duel.difficulty, 5)

    def test_directional_moves(self):
        for keys, name in [("dj","Lunge"),("sk","Sweep"),("wk","Flying kick"),
                           ("j","Jab"),("k","Heavy"),("l","Volley"),("u","Spark"),
                           ("i","Shield rush")]:
            r = mirror()
            r.step_duel(set(keys))
            self.assertEqual(r.duel.fighters[0].move, name)
        self.tick("d",10)
        self.assertGreater(self.p.x,300)
        self.tick("w")
        self.tick(count=20)
        self.assertGreater(self.p.y,100)
        self.tick(count=32)
        self.assertEqual(self.p.y,0)
        self.tick("s")
        self.assertTrue(self.p.crouch)

    def test_combo_and_input_buffer(self):
        self.e.x = self.p.x+107
        self.tick("j")
        self.tick(count=18)
        self.tick("j")
        self.tick(count=6)
        self.assertEqual(self.p.move,"Cross")
        self.tick(count=14)
        self.tick("k")
        self.tick(count=7)
        self.assertEqual(self.p.move,"Finisher")
        self.tick(count=12)
        self.assertLess(self.e.hp,50)

    def test_block_dodge_crouch_parry(self):
        for keys, result in [("b","Parry!"), (" ",""), ("s","")]:
            r = mirror()
            d = r.duel
            d.shots.append(Shot(1, 319, 122, -13, "Volley"))
            r.step_duel(set(keys))
            self.assertEqual(d.fighters[0].hp, r.hero.hp)
            self.assertEqual(d.fighters[0].caption,result)
        self.tick("b",15)
        self.d.shots.append(Shot(1,319,122,-13,"Volley"))
        self.tick("b")
        self.assertTrue(self.p.caption.startswith("Block"))
        self.assertLess(self.p.hp,self.r.hero.hp)

    def test_cycle_mirrored_skills(self):
        for job in CLASSES:
            h = Run.new("X",job,0).hero
            h.skills = list(JOBS[job])[1:]
            d = Duel.start(h,23,0)
            self.assertEqual(d.skills,known(h)[4:])
            d.step(h,{"e","i"})
            self.assertEqual(d.fighters[0].move,d.skills[1])
            self.assertGreater(d.fighters[0].cooldown,0)

    def test_first_loss_safe_later_loss_resets(self):
        self.p.hp = 1
        self.d.shots.append(Shot(1,319,122,-13,"Spark"))
        self.tick()
        self.assertEqual((self.r.phase,self.r.resets),("challenge",0))
        self.r.act("Begin duel")
        self.r.duels_won = 1
        self.r.duel.fighters[0].hp = 1
        self.r.duel.shots.append(Shot(1,319,122,-13,"Spark"))
        self.tick()
        self.assertEqual((self.r.floor,self.r.resets), (0,1))

    def test_boss_preserved_and_single_gift(self):
        for floor in [15,16]:
            r = mirror(floor=floor)
            play_duel(r)
            self.assertEqual(r.phase,"aftermath")
            r.act("Take the shard")
            self.assertRaises(ValueError,r.act,"Let it go")
            if floor==15:
                self.assertEqual(r.foe.name,"Warden of Roots")
                self.assertTrue(r.foe.riposte)
            else:
                self.assertEqual((r.floor,r.phase),(17,"lobby"))

    def test_specific_boss_counters(self):
        for floor in (10,30):
            r = Run.new("Ash","Knight",0)
            r.phase,r.floor="lobby",floor
            r.start_battle()
            r.foe.hp = r.foe.health//2
            r.act("Strike")
            self.assertTrue(r.foe.second)
            if floor == 30:
                self.assertEqual(r.foe.intent,"Collect")
                r.act("Brace")
                self.assertTrue(r.foe.marked)
            else:
                self.assertEqual(r.foe.intent,"Entangle")


class EquipmentAndSaveTests(unittest.TestCase):
    def setUp(self):
        with NamedTemporaryFile(dir=Path.cwd(),delete=False) as f:
            self.path=Path(f.name)
        self.addCleanup(self.path.unlink,missing_ok=True)

    def test_duel_history_allows_basic_attacks_and_real_wards(self):
        for job in CLASSES:
            for key in ("j", "i"):
                r = mirror(job)
                r.step_duel({key})
                self.assertEqual(bool(r.duel.fighters[0].ward), key == "i")
                storage.save(r, self.path)
                self.assertEqual(storage.load(self.path), r)

    def test_invalid_duel_history_rejected_before_resume(self):
        for ward, last in ((10, "MissingSkill"), (0, "MissingSkill"), (10, ""),
                           (10, "Jab"), (10, "Frost veil"), (-1, "Shield rush")):
            r = mirror()
            target = r.duel.fighters[1]
            target.ward, target.last = ward, last
            storage.save(r, self.path)
            self.assertRaises(ValueError, storage.load, self.path)

    def test_swap_and_temper_reserve(self):
        r=Run.new("Ash","Mage",4)
        r.act("Find the missing")
        h=r.hero
        old,new=Gear("Accessory","A",0,3),Gear("Accessory","B",1,5)
        h.carry(old)
        h.carry(new)
        h.gold=1000
        self.assertIs(h.reserve[0],new)
        r.equipment(1,True)
        self.assertEqual((new.rank,h.bonus("Accessory")),(1,3))
        r.equipment(1)
        self.assertEqual(h.bonus("Accessory"),7)
        r.equipment(0)
        self.assertFalse(h.gear)
        r.equipment(1)
        storage.save(r,self.path)
        self.assertEqual(storage.load(self.path),r)
        r.act("Battle Room")
        self.assertRaises(ValueError,r.equipment,0)

    def test_save_in_motion_and_legacy_migration(self):
        r = mirror()
        r.step_duel({"l"})
        for _ in range(18):
            r.step_duel(set())
        self.assertTrue(r.duel.shots)
        storage.save(r,self.path)
        replay=storage.load(self.path)
        for _ in range(100):
            for run in (r,replay):
                run.step_duel({"d"})
        self.assertEqual(replay,r)
        legacy=asdict(Run.new("Archer","Archer",10))
        for k in ("next_duel","duel","duels_won","remnant_move","omen"):
            legacy.pop(k)
        legacy["hero"].pop("reserve")
        self.path.write_text(json.dumps({"version":1,"run":legacy}))
        upgraded=storage.load(self.path)
        self.assertEqual(upgraded.hero.reserve,[])
        self.assertIn(upgraded.next_duel,range(11,21))
