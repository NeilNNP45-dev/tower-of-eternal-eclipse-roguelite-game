"""Pygame presentation primitives. Hit regions are rebuilt with each screen."""
from functools import lru_cache
import pygame as pg

INK = "#090e1a"
PANEL = "#101725"
FACE = "#171f31"
EDGE = "#414659"
GOLD = "#eac586"
LIGHT = "#fff0d3"
MUTED = "#b3bece"
WHITE = "#f1f1ec"
RED = "#e57c76"
BLUE = "#88bdfa"
GREEN = "#79d2b4"


@lru_cache(maxsize=80)
def font(size, serif=False, bold=False):
    family = "georgia,dejavuserif,timesnewroman" if serif else "tahoma,dejavusans,arial"
    return pg.font.SysFont(family, size, bold)


class Painter:
    def __init__(self):
        self.canvas = pg.Surface((1280, 720)).convert()
        self.mouse = (-1, -1)
        self.zones = []
        self.keys = {}
        self.overflows = set()

    def clear_controls(self):
        self.zones.clear()
        self.keys.clear()

    def line(self, a, b, colour=EDGE):
        pg.draw.line(self.canvas, colour, a, b)

    def box(self, rect, fill=PANEL, edge=EDGE):
        pg.draw.rect(self.canvas, fill, rect, border_radius=4)
        if edge:
            pg.draw.rect(self.canvas, edge, rect, 1, border_radius=4)

    def text(self, text, x, y, size=18, colour=WHITE, serif=False, bold=False, align="left", width=1260):
        text = str(text)
        face = font(size, serif, bold)
        while face.size(text)[0] > width and size > 13:
            size -= 1
            face = font(size, serif, bold)
        if face.size(text)[0] > width:
            self.overflows.add(text)
            while text and face.size(text + "...")[0] > width:
                text = text[:-1]
            text += "..."
        image = face.render(text, True, colour)
        rect = image.get_rect()
        setattr(rect, align, x)
        rect.centery = y
        self.canvas.blit(image, rect)

    def paragraph(self, words, x, y, width, size=19, lines=3, colour=MUTED, serif=False):
        for point in range(size, 12, -1):
            rows = [""]
            face = font(point, serif)
            for word in words.split():
                trial = (rows[-1] + " " + word).strip()
                if face.size(trial)[0] > width:
                    rows.append(word)
                else:
                    rows[-1] = trial
            if len(rows) <= lines:
                break
        if len(rows) > lines:
            self.overflows.add(words)
        for i, line in enumerate(rows[:lines]):
            self.text(line, x, y+i*(point+5), point, colour, serif, width=width)

    def button(self, rect, label, action, hint="", key="", enabled=True, primary=False):
        r = pg.Rect(rect)
        hot = r.collidepoint(self.mouse) and enabled
        if enabled:
            self.zones.append((r, action))
            if key:
                self.keys[key] = action
        fill = "#382d23" if primary else FACE
        if hot:
            fill = "#51402c" if primary else "#283349"
        self.box(r, fill if enabled else PANEL, GOLD if hot or (primary and enabled) else EDGE)
        colour = LIGHT if hot or primary else WHITE
        if not enabled:
            colour = "#8892a5"
        left = r.x + 14
        if key:
            self.text(key.upper(), left, r.centery, 14, GOLD if enabled else colour, bold=True)
            left += 25 if len(key) == 1 else 39
        if hint:
            self.text(label, left, r.centery-11, 19, colour, bold=True, width=r.right-left-9)
            self.text(hint, left, r.centery+12, 16, MUTED if enabled else colour, width=r.right-left-9)
        elif key:
            self.text(label, left, r.centery, 17, colour, bold=True, width=r.right-left-8)
        else:
            self.text(label, r.centerx, r.centery, 21, colour, True, align="centerx", width=r.w-15)

    def grid(self, choices, x, y, w, columns=3, height=56, start=1):
        step = (w + 10) // columns
        for i, c in enumerate(choices):
            rect = (x + i % columns * step, y + i // columns * (height + 8), step-10, height)
            self.button(rect, c.key, ("act", c.key), c.hint, str(i+start), c.enabled)

    def bar(self, x, y, w, value, maximum, colour, height=7):
        pg.draw.rect(self.canvas, "#303348", (x, y, w, height))
        pg.draw.rect(self.canvas, colour, (x, y, int(w * value / maximum), height))

    def modal(self, title, subtitle=""):
        self.canvas.blit(self.art.shade, (0, 0))
        self.clear_controls()
        self.box((134, 65, 1012, 590), PANEL, GOLD)
        self.text(title, 180, 122, 40, LIGHT, True)
        self.text(subtitle, 181, 171, 19, MUTED, width=900)
        self.line((180, 200), (1100, 200))
        self.button((977, 102, 123, 42), "Back", "back", key="esc")
