"""Mouse and keyboard frontend. Autosave after every successful decision."""
from pathlib import Path
import secrets

import pygame as pg

from .. import __version__
from ..gameplay import storage
from ..characters.abilities import BOOK, JOBS, COMMON
from . import panels
from .art import Art
from ..gameplay.balance import PASSIVES
from .interface import INK, GOLD, LIGHT, MUTED, WHITE, RED, font
from ..gameplay.run import Run
from .screens import Screens, GUIDE
from ..audio.sound import Bells
from ..gameplay.world import REGIONS


class App(Screens):
    def __init__(self, path=storage.SAVE):
        super().__init__()
        self.path = Path(path)
        self.art = Art()
        preferences = self.path.with_name("eclipse-audio.json") if self.path == storage.SAVE else self.path.with_suffix(".audio.json")
        self.sounds = Bells(preferences)
        self.practice = False
        self.selection = 0
        self.previous = ""
        self.countdown = self.accumulator = 0.
        self.pressed = set()
        self.effects = []
        self.t = 0
        self.attack_time = -1
        self.screen, self.overlay = "title", ""
        self.run = self.saved = None
        self.damaged = self.dirty = False
        self.running = True
        self.name = self.warning = ""
        self.read_journey()

    def read_journey(self):
        self.saved = self.recovery = None
        self.damaged = self.unreadable = False
        self.warning = ""
        try:
            self.saved = storage.load(self.path)
        except FileNotFoundError:
            pass
        except OSError:
            self.unreadable = True
            self.warning = "Cannot read your save. Check file access, then retry."
        except ValueError as error:
            self.damaged = True
            self.warning = str(error)
        self.check_backup()

    def check_backup(self):
        try:
            self.has_backup = self.path.with_suffix(".bak").is_file()
        except OSError:
            self.has_backup = False

    def return_after_error(self):
        # A failed action may have partially changed the run. Never persist it on quit.
        self.screen, self.overlay = "title", ""
        self.practice = self.dirty = False
        self.run = None
        self.pressed.clear()
        self.read_journey()
        if not self.warning:
            self.warning = "Action interrupted. Returned to the title without saving that action."

    def start_journey(self, restoring=False):
        if self.unreadable:
            return
        replacing = self.saved is not None or self.damaged
        if restoring:
            if self.overlay != "restore" or not self.recovery:
                return
            candidate = self.recovery
        else:
            if replacing and self.overlay != "replace":
                return
            candidate = Run.new(self.name, self.job, secrets.randbits(48))
        try:
            storage.start_journey(candidate, self.path, replacing=replacing, restoring=restoring)
        except OSError:
            self.screen, self.overlay = "title", ""
            self.read_journey()
            if not self.unreadable:
                self.warning = "Could not safely start this journey. Check file access and disk space."
            return
        self.saved = candidate
        self.dirty = self.damaged = False
        self.warning = ""
        self.check_backup()
        self.handle("continue")

    def panels(self):
        panel = self.overlay
        if panel == "guide":
            self.modal("How to play", "Click a choice or use its number. Esc returns to the previous screen.")
            for i, (topic, desc) in enumerate(GUIDE):
                y = 243 + 78*i
                self.text(topic, 182, y, 22, GOLD, True)
                self.paragraph(desc, 328, y, 756, 18)
        elif panel == "unsaved":
            self.modal("Unsaved changes", "Saving failed. Continue playing to retry, or quit and lose unsaved progress.")
            self.button((182, 310, 324, 55), "Continue playing", "back", key="1")
            self.button((526, 310, 308, 55), "Quit without saving", "quit", key="2")
        elif panel == "replace":
            self.modal("Begin again?", "This replaces the current journey, including its levels and journal.")
            note = ("The unreadable data will be kept in a separate dated backup." if self.damaged else
                    "Your current journey will become the new backup. Press R at the title to restore it.")
            self.text(note, 182, 253, 20, MUTED, width=900)
            self.button((182, 310, 350, 55), "Replace and enter", "begin", key="1", primary=True)
            self.button((553, 310, 230, 55), "Cancel", "back", key="2")
        elif panel == "restore":
            r = self.recovery
            self.modal("Restore backup?", "The backup will become your active journey. Any current save will be kept separately.")
            self.text(f"{r.hero.name}   /   {r.hero.job}   /   Floor {r.floor}", 182, 253, 22, GOLD)
            self.button((182, 310, 350, 55), "Restore and enter", "restore_confirm", key="1", primary=True)
            self.button((553, 310, 230, 55), "Cancel", "back", key="2")
        elif panel == "menu":
            self.modal("Pause", "The game saves locally after each action. F11 toggles fullscreen.")
            for i, (name, key) in enumerate([("Resume", "back"), ("How to play", "guide"),
                                            ("Audio settings", "audio"),
                                            ("Return to title" if self.practice else "Save and return to title", "home"), ("Quit" if self.practice else "Save and quit", "quit")]):
                self.button((182, 232 + i*77, 490, 58), name, key, key=str(i+1))
        elif panel == "audio":
            panels.audio(self)
        elif panel == "result":
            self.modal("Practice complete", self.run.log[-1])
            self.button((183,267,362,56),"Try again",("pick",self.run.hero.job),key="1")
            self.button((183,345,362,56),"Return to title","home",key="2")
        elif panel:
            r, h = self.run, self.run.hero
            if panel == "stats":
                self.modal("Character", PASSIVES[h.job] + f"      /      {h.points} points available")
                self.text(f"Physical {h.power(False)}     Magic {h.power(True)}     Guard {h.guard}     Critical {h.crit:.0%}",
                          182, 241, 20, GOLD)
                self.grid(r.choices(panel), 182, 283, 914, 2, 65)
                self.text("Select an attribute in a lobby to spend one point. Each level adds two points.",
                          182, 535, 18, MUTED)
                self.text(f"Reason to climb    /    {r.motive or 'Undecided'}", 182, 590, 20, LIGHT, True)
            elif panel in ("bag","gear"):
                panels.pack(self)
            elif panel == "skills":
                self.modal("Techniques", "Damage estimates include current bonuses. You can use any technique you have learned.")
                self.grid(r.choices()[5:], 182, 238, 914, 2, 72)
                self.text("A critical hit deals 1.7x damage. A graze deals about one ninth of normal damage.",
                          182, 587, 18, MUTED)
            elif panel == "journal":
                self.modal("Journal", f"Best {r.best}    /    Trust {r.favours}    /    Fragments {len(r.memories)}/6     •     Collect 3 for a stronger opening on Floor 50, all 6 for Floor 100.")
                for i, region in enumerate(REGIONS):
                    y = 234 + i*52
                    found = i in r.memories
                    self.text(region.relic if found else "Undiscovered", 182, y, 18, GOLD if found else MUTED, True, width=200)
                    self.paragraph(region.memory if found else "Explore a landing or visit a library.", 404, y, 679, 16, 2)
                self.button((182, 561, 265, 53), "Recent actions", "log", key="1")
                self.button((468, 561, 265, 53), "Ability book", "book", key="2")
            elif panel == "log":
                self.modal("Recent actions", "Most recent entry first")
                for i, line in enumerate(reversed(r.log[-12:])):
                    self.text(line, 182, 233+i*33, 18, WHITE if i == 0 else MUTED, width=909)
            elif panel == "book":
                panels.book(self)

    def draw(self):
        track = "vigil"
        if self.screen == "play":
            if self.run.phase in ("challenge", "duel"):
                track = "duel"
            elif self.run.foe:
                track = "crown" if self.run.floor%5 == 0 else "steel"
        self.sounds.score(track)
        self.clear_controls()
        if self.screen == "play":
            self.game()
        else:
            self.title_screen()
        if self.overlay:
            self.panels()
        if self.warning:
            self.box((291, 4, 698, 40), INK, RED)
            self.text(self.warning, 640, 24, 17, RED, align="centerx", width=682)

    def persist(self):
        if self.practice:
            return True
        try:
            storage.save(self.run, self.path)
        except OSError:
            self.warning = "Could not save. Check write access and retry from Menu."
            self.dirty = True
            return False
        self.warning, self.dirty, self.damaged = "", False, False
        self.saved = self.run
        return True

    def act(self, key):
        r = self.run
        if key == "All equipment":
            self.overlay, self.selection = "gear", 0
            return
        if key == "Techniques":
            self.overlay = "skills"
            return
        view = self.overlay if self.overlay in ("stats", "bag") else "main"
        battle = bool(r.foe)
        old_hp, enemy_hp = r.hero.hp, r.foe.hp if r.foe else 0
        try:
            r.act(key, view)
        except (ValueError, KeyError, IndexError):
            self.return_after_error()
            return
        if r.duel:
            self.countdown = 2.95
            self.accumulator = 0
            self.pressed.clear()
        if battle and r.foe:
            self.effects = [key, enemy_hp-r.foe.hp, old_hp-r.hero.hp, "crit" in r.log[-1]]
        if view != "stats":
            self.overlay = ""
        if battle:
            self.attack_time = self.t if r.foe else -1
            sound = "parry" if key=="Brace" else "cast" if key in BOOK and BOOK[key].magic else "hit"
            self.sounds.play(sound if r.foe else "fall" if r.phase == "fallen" else "rise")
        else:
            self.sounds.play("tap")
        self.persist()

    def handle(self, action):
        if not action:
            return
        if action == "retry":
            self.read_journey()
            return
        if self.unreadable and action in ("create", "begin", "continue", "restore", "restore_confirm"):
            return
        if action == "restore":
            try:
                self.recovery = storage.load(self.path.with_suffix(".bak"))
            except (OSError, ValueError):
                self.warning = "Could not open the backup. Your current save has not changed."
                return
            self.overlay = "restore"
            return
        if isinstance(action, tuple):
            kind, value = action
            if kind == "act":
                self.act(value)
                return
            if kind == "volume":
                self.sounds.adjust(*value)
                self.sounds.play("tap")
                return
            if kind == "select":
                self.selection = value
                self.sounds.play("tap")
                return
            self.job = value
            if self.practice:
                self.run = Run.new(self.name, value, 73)
                self.run.phase, self.run.floor = "challenge", 11
                self.run.hero.skills = list(JOBS[value])[1:] + list(COMMON)
                self.overlay, self.screen = "", "play"
                return
            if self.saved or self.damaged:
                self.overlay = "replace"
                return
            action = "begin"
        if action == "back":
            if self.overlay == "result":
                self.handle("home")
                return
            if self.overlay:
                self.overlay = {"book": "journal", "log": "journal", "audio": self.previous}.get(self.overlay, "")
                if self.run and self.run.duel and not self.overlay:
                    self.countdown = 1.95
                    self.pressed.clear()
            elif self.screen == "create":
                self.practice = False
                self.screen = "title"
            elif self.screen == "play":
                self.overlay = "menu"
                if self.run.duel:
                    self.persist()
        elif action in ("quit", "home"):
            if self.screen == "play" and not self.persist():
                if action == "quit" and self.overlay == "unsaved":
                    self.running = False
                elif action == "quit":
                    self.overlay = "unsaved"
                return
            self.screen, self.overlay = "title", ""
            self.practice = False
            self.running = action != "quit"
        elif action in ("swap","upgrade"):
            h = self.run.hero
            try:
                piece = h.pieces()[self.selection]
                self.run.equipment(self.selection, action=="upgrade")
            except (ValueError, KeyError, IndexError):
                self.return_after_error()
                return
            self.selection = next(i for i,g in enumerate(h.pieces()) if g is piece)
            self.persist()
            self.sounds.play("rise" if action=="upgrade" else "tap")
            return
        elif action == "audio":
            self.previous, self.overlay = self.overlay, "audio"
        elif action == "test":
            self.sounds.play("bell")
            return
        elif action == "restart":
            self.sounds.restart()
            return
        elif action in ("begin", "restore_confirm"):
            self.start_journey(restoring=action == "restore_confirm")
            return
        elif action == "continue":
            self.run = self.saved
            self.screen, self.overlay = "play", ""
            self.countdown = 2.95 if self.run.duel else 0
            self.accumulator = 0
            self.pressed.clear()
            self.sounds.play("start")
            return
        elif action in ("create","practice"):
            self.screen, self.name = "create", ""
            self.practice = action == "practice"
        else:
            if action=="menu" and self.run.duel:
                self.persist()
            self.selection = 0
            self.overlay = action
        self.sounds.play("tap")

    def advance(self, elapsed, held):
        if self.screen != "play" or self.overlay or not self.run.duel:
            return
        if self.countdown > 0:
            self.countdown = max(0, self.countdown-elapsed)
            self.pressed.clear()
            return
        self.accumulator += min(elapsed,.10)
        while self.accumulator >= 1/60:
            self.accumulator -= 1/60
            try:
                cue = self.run.step_duel(held | self.pressed)
            except (ValueError, KeyError, IndexError):
                self.return_after_error()
                return
            self.pressed.clear()
            if cue:
                self.sounds.play(cue)
            if not self.run.duel:
                if self.practice:
                    self.run.record("Victory!" if self.run.phase=="aftermath" else "The Remnant wins. Try parrying its first strike.")
                    self.overlay = "result"
                self.persist()
                break

    def event(self, e):
        if e.type == pg.QUIT:
            self.handle("quit")
        elif e.type == pg.WINDOWFOCUSLOST:
            if self.screen == "play" and self.run.duel and not self.overlay:
                self.handle("menu")
        elif e.type == pg.MOUSEBUTTONDOWN:
            if e.button == 1:
                self.handle(next((a for rect, a in self.zones if rect.collidepoint(self.mouse)), None))
            elif e.button == 3:
                self.handle("back")
        elif e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                self.handle("back")
            elif self.screen == "play" and self.run.duel and not self.overlay:
                if e.key in (pg.K_LSHIFT, pg.K_RSHIFT):
                    self.pressed.add("b")
                elif e.unicode:
                    self.pressed.add(e.unicode.lower())
            elif self.screen == "create" and not self.overlay and e.key == pg.K_BACKSPACE:
                self.name = self.name[:-1]
            elif e.unicode and e.unicode.lower() in self.keys:
                self.handle(self.keys[e.unicode.lower()])
            elif self.screen == "create" and not self.overlay and e.unicode.isprintable():
                self.name = (self.name + e.unicode)[:16]


def main():
    pg.mixer.pre_init(22050, -16, 1, 512)
    pg.init()
    pg.display.set_caption(f"Tower of Eternal Eclipse v{__version__}")
    w, h = pg.display.get_desktop_sizes()[0]
    scale = min(1, w/1300, h/820)
    size = (int(1280*scale), int(720*scale))
    window = pg.display.set_mode(size, pg.RESIZABLE)
    try:
        app = App()
    except (OSError, pg.error, ValueError) as error:
        print(f"Could not load the game artwork. Extract the entire ZIP, including tower/assets, and try again.\n{error}")
        font.cache_clear()
        pg.quit()
        return 1
    pg.display.set_icon(pg.transform.smoothscale(app.art.sprite(0, 64, False, False), (48, 48)))
    clock = pg.time.Clock()
    full = False
    while app.running:
        dt = clock.tick(60)/1000
        app.t = pg.time.get_ticks()/1000
        state = pg.key.get_pressed()
        held = {k for k in "ads" if state[ord(k)]}
        if state[pg.K_LSHIFT] or state[pg.K_RSHIFT]:
            held.add("b")
        app.advance(dt,held)
        target = app.canvas.get_rect().fit(window.get_rect())
        def relative(pos):
            return ((pos[0]-target.x)*1280//target.w, (pos[1]-target.y)*720//target.h)
        app.mouse = relative(pg.mouse.get_pos())
        app.draw()
        for event in pg.event.get():
            if event.type == pg.KEYDOWN and event.key == pg.K_F11:
                full = not full
                window = pg.display.set_mode((0, 0) if full else size, pg.FULLSCREEN if full else pg.RESIZABLE)
            elif event.type in (pg.QUIT, pg.KEYDOWN, pg.MOUSEBUTTONDOWN, pg.WINDOWFOCUSLOST):
                if event.type == pg.MOUSEBUTTONDOWN:
                    app.mouse = relative(event.pos)
                app.event(event)
                app.draw()
        window.fill((4, 5, 9))
        frame = app.canvas if target.size == (1280, 720) else pg.transform.smoothscale(app.canvas, target.size)
        window.blit(frame, target)
        pg.display.flip()
    # Font objects belong to the current SDL session, even when Python stays open.
    font.cache_clear()
    pg.quit()
    return 0
