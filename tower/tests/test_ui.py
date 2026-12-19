"""Render actual Pygame surfaces and drive the public controls without a display."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
try:
    import pygame as pg
    from tower.ui import App, main
except ModuleNotFoundError as exc:
    if exc.name != "pygame":
        raise
    pg = None

from tower import storage
from tower.run import Run
from tower.simulate import decide, play_duel


@unittest.skipUnless(pg, "Requires Pygame")
class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.init()
        pg.display.set_mode((1280, 720))

    @classmethod
    def tearDownClass(cls):
        from tower.interface import font
        font.cache_clear()
        pg.quit()

    def setUp(self):
        with NamedTemporaryFile(dir=Path.cwd(), delete=False) as file:
            self.path = Path(file.name)
        self.path.unlink()
        self.addCleanup(self.path.unlink, missing_ok=True)
        self.app = App(self.path)

    def press(self, key):
        self.app.draw()
        self.app.event(pg.event.Event(pg.KEYDOWN, key=pg.key.key_code(key), unicode=key))

    def test_menu_mouse_keyboard_and_resume(self):
        a = self.app
        self.press("1")
        self.press("z")
        self.press("2")
        self.assertEqual(a.run.hero.name, "z")
        self.assertEqual(a.run.hero.job, "Archer")
        self.press("1")
        a.draw()
        a.mouse = next(rect.center for rect, action in a.zones if action == ("act", "Battle Room"))
        a.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1))
        self.press("4")
        self.assertEqual(a.run.foe.turn, 1)
        for key, panel in (("b", "bag"), ("c", "stats"), ("j", "journal")):
            self.press(key)
            self.assertEqual(a.overlay, panel)
            self.press("escape")
        self.press("escape")
        self.press("4")
        self.assertEqual(a.screen, "title")
        self.press("1")
        self.assertEqual(a.run, storage.load(self.path))
        self.assertFalse(a.warning)

    def test_full_rendered_climb(self):
        a = self.app
        a.screen = "play"
        a.run = Run.new("Mira", "Knight", 8)
        for i in range(1500):
            a.t = .9 * i
            a.draw()
            if a.run.phase == "ending":
                break
            if a.run.duel:
                play_duel(a.run)
                continue
            key, view = decide(a.run)
            if view != "main":
                a.handle(view)
                a.draw()
            elif a.run.foe and key in a.run.hero.skills:
                a.handle(("act", "Techniques"))
                a.draw()
            self.assertIn(("act", key), a.keys.values())
            a.handle(("act", key))
            if a.overlay:
                a.handle("back")
        self.assertEqual(a.run.phase, "ending")
        self.assertFalse(a.overflows)
        self.assertEqual(a.run, storage.load(self.path))

    def test_main_loop(self):
        with patch("tower.ui.App", return_value=self.app), patch.object(pg.event, "get", return_value=[pg.event.Event(pg.QUIT)]):
            self.assertEqual(main(), 0)
        pg.init()
        pg.display.set_mode((1280, 720))

    def test_practice_does_not_change_save(self):
        a = self.app
        a.saved = Run.new("Ash","Knight",12)
        storage.save(a.saved, self.path)
        before = self.path.read_bytes()
        self.press("p")
        self.press("2")
        self.press("1")
        self.assertTrue(a.practice)
        a.countdown = 0
        self.press("j")
        a.advance(.05,set())
        self.assertEqual(a.run.duel.fighters[0].move,"Jab")
        a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        tick = a.run.duel.tick
        a.advance(.1,set())
        self.assertEqual(tick,a.run.duel.tick)
        self.press("4")
        self.assertEqual(a.screen,"title")
        self.assertEqual(before,self.path.read_bytes())

    def test_first_options_have_no_phantom_focus(self):
        from tower.interface import FACE
        a = self.app
        self.press("1")
        self.press("1")
        a.draw()
        self.assertEqual(a.canvas.get_at((413,589)),pg.Color(FACE))
        self.press("1")
        a.run.hero.earn(100)
        self.press("c")
        a.draw()
        self.assertEqual(a.canvas.get_at((191,293)),pg.Color(FACE))

    def test_gear_tab_and_inventory_selection(self):
        from tower.items import Gear
        a = self.app
        self.press("1")
        self.press("1")
        self.press("1")
        h = a.run.hero
        h.gold=200
        for n in range(8):
            h.carry(Gear("Weapon",f"Sword {n}",2,7+n))
        self.press("b")
        self.press("e")
        self.press("d")
        self.press("2")
        self.press("u")
        self.assertEqual(h.pieces()[6].rank,1)
        self.press("f")
        self.assertEqual(h.gear["Weapon"].name,"Sword 6")
        self.assertFalse(a.overflows)
        self.assertEqual(storage.load(a.path),a.run)

    def test_supplies_require_explicit_use(self):
        a = self.app
        self.press("1")
        self.press("3")
        self.press("1")
        h = a.run.hero
        h.mana = 0
        h.give("Blue phial")
        self.press("b")
        self.press("2")
        self.assertEqual(h.mana,0)
        self.press("u")
        self.assertEqual(h.mana,h.pool)
        self.press("j")
        self.press("2")
        self.press("2")
        self.assertEqual(a.overlay,"book")
        self.assertEqual(a.selection,1)

    def test_soundtrack_and_levels(self):
        from tower.sound import TRACKS
        a = self.app
        for key in TRACKS:
            a.sounds.score(key)
            self.assertTrue(pg.mixer.music.get_busy())
        self.addCleanup(a.sounds.path.unlink,missing_ok=True)
        a.sounds.adjust("effects",-10)
        a.sounds.adjust("music",10)
        self.assertAlmostEqual(pg.mixer.music.get_volume(),.45,delta=.01)
        self.assertAlmostEqual(a.sounds.sounds["bell"].get_volume(),.65,delta=.01)
        a.sounds.play("bell")
        self.assertTrue(pg.mixer.get_busy())
