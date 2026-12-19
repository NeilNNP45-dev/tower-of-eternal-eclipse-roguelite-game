"""Local score, synthesised effects, independent volume and device diagnostics."""
from array import array
import json
from math import exp, sin, tau
from pathlib import Path
from random import Random

import pygame as pg

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "music"
TRACKS = {"vigil": "Vigil at the Gate", "steel": "Tempered Steel",
          "crown": "Beneath the Crown", "duel": "The Other Pulse"}


class Bells:
    def __init__(self, preferences):
        self.path = preferences
        self.music, self.effects = 35, 75
        try:
            prefs = json.loads(self.path.read_text(encoding="utf8"))
            self.music, self.effects = [min(100,max(0,int(prefs[k]))) for k in ("music","effects")]
        except (OSError, KeyError, ValueError, TypeError, OverflowError):
            pass
        self.initialise()

    def initialise(self):
        self.sounds = {}
        self.current = ""
        self.status = ""
        try:
            if not pg.mixer.get_init():
                pg.mixer.init(22050, -16, 2, 512)
            rate, bits, channels = pg.mixer.get_init()
            if bits != -16:
                pg.mixer.quit()
                pg.mixer.init(22050,-16,2,512,allowedchanges=0)
                rate, bits, channels = pg.mixer.get_init()
            self.status = f"Ready   /   {rate} Hz   /   {channels} channels   /   {abs(bits)} bit"
            noise = Random(182)
            for key, root, length in [("tap", 550, .12), ("hit", 105, .23), ("fall", 88, 1.2),
                                      ("rise", 330, .75), ("start", 220, 1.5), ("parry", 740, .5),
                                      ("swing", 142, .25), ("cast", 460, .5), ("bell", 587, 1.4)]:
                samples = array("h")
                for i in range(int(rate * length)):
                    t = i / rate
                    phase = tau * root * t
                    if key in ("hit","swing"):
                        value = noise.uniform(-1,1) * (.8 if key=="hit" else .34)
                        if key == "hit":
                            value += sin(phase*(1.3-2*t))
                    else:
                        phase *= 1 + (.9*t if key=="cast" else -.28*t if key=="fall" else 0)
                        value = sin(phase) + .5*sin(phase*1.5) + .27*sin(phase*3.01)
                        if key in ("parry","bell"):
                            value += .5*sin(phase*4.19)
                    samples.extend([int(10400*value*min(1,i/64)*exp(-5*t/length))]*channels)
                self.sounds[key] = pg.mixer.Sound(buffer=samples)
            self.adjust()
        except pg.error as exc:
            self.sounds.clear()
            self.status = f"Audio unavailable   /   {exc}"

    def adjust(self, name=None, change=0):
        if name:
            setattr(self, name, min(100,max(0,getattr(self,name)+change)))
            try:
                self.path.write_text(json.dumps(dict(music=self.music, effects=self.effects)),encoding="utf8")
            except OSError:
                self.status = "Could not store audio preferences."
        if pg.mixer.get_init():
            pg.mixer.music.set_volume(self.music/100)
            for sound in self.sounds.values():
                sound.set_volume(self.effects/100)

    def score(self, key):
        if self.current == key or not self.sounds:
            return
        self.current = key
        try:
            pg.mixer.music.load(str(ASSETS/(key+".wav")))
            pg.mixer.music.set_volume(self.music/100)
            pg.mixer.music.play(-1, fade_ms=300)
        except (pg.error, OSError):
            self.status = f"Cannot load {key}.wav. Extract the full tower/assets folder, then restart audio."

    def play(self, key):
        if key in self.sounds:
            self.sounds[key].play()

    def restart(self):
        pg.mixer.quit()
        self.initialise()
        self.play("bell")
