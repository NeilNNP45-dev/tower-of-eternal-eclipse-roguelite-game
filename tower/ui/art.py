"""Load original atlases once. All coordinates here use the 1280 x 720 stage."""
from functools import lru_cache
from pathlib import Path
from math import sin

import pygame as pg


ROOT = Path(__file__).resolve().parents[1] / "assets" / "images"
# Each atlas entry is a tightly bounded source rectangle, including capes and weapons.
CELLS = [
    (0, 5, 327, 305), (328, 3, 280, 301), (615, 0, 320, 310), (940, 0, 314, 306),
    (0, 322, 313, 315), (316, 306, 295, 330), (611, 319, 320, 313), (933, 307, 321, 330),
    (0, 660, 289, 254), (289, 660, 339, 252), (628, 647, 307, 265), (935, 642, 319, 286),
    (0, 942, 292, 308), (293, 927, 337, 323), (630, 940, 282, 310), (912, 946, 342, 304),
    (0, 0, 310, 303), (318, 0, 297, 303), (621, 0, 303, 303), (940, 0, 314, 303),
    (0, 310, 312, 308), (315, 310, 306, 308), (628, 310, 309, 308), (942, 310, 312, 308),
    (0, 622, 310, 300), (312, 622, 302, 300), (615, 622, 315, 300), (935, 622, 319, 300),
    (0, 933, 294, 320), (294, 928, 318, 325), (616, 930, 319, 323), (936, 930, 318, 323),
]


def load(name):
    return pg.image.load(str(ROOT / (name + ".png")))


def fade(width, height, strength, reverse=False):
    surface = pg.Surface((width, height), pg.SRCALPHA)
    for i in range(height):
        y = height - i - 1 if reverse else i
        pg.draw.line(surface, (6, 9, 19, int(strength * (1 - i / height) ** 2)), (0, y), (width, y))
    return surface


class Art:
    def __init__(self):
        self.title = pg.transform.smoothscale(load("spire").convert(), (1280, 720))
        self.arena = pg.transform.smoothscale(load("arena").convert(), (1280, 720))
        self.icons = load("icons").convert()
        self.cast = [load(name).convert_alpha() for name in ("cast", "court")]
        self.scenes = []
        for name, edges in [("halls", (0, 391, 809, 1254)), ("summit", (0, 416, 810, 1254))]:
            source = load(name).convert()
            for a, b in zip(edges, edges[1:]):
                rect = (0, a + 2, source.get_width(), b - a - 4)
                stage = pg.transform.smoothscale(source.subsurface(rect), (1280, 390))
                stage.blit(fade(1280, 95, 175), (0, 0))
                stage.blit(fade(1280, 65, 205, True), (0, 325))
                self.scenes.append(stage)
        self.shade = pg.Surface((1280, 720), pg.SRCALPHA)
        self.shade.fill((4, 6, 15, 206))
        self.shadow = pg.Surface((218, 27), pg.SRCALPHA)
        for i in range(12):
            pg.draw.ellipse(self.shadow, (5, 4, 15, 13 * i), (i*5, i, 218 - i*10, 27 - i*2))

    @lru_cache(maxsize=96)
    def sprite(self, index, height, left, phantom):
        cell = self.cast[index // 16].subsurface(CELLS[index])
        width = round(cell.get_width() * height / cell.get_height())
        sprite = pg.transform.smoothscale(cell, (width, height))
        if left:
            sprite = pg.transform.flip(sprite, True, False)
        if phantom:
            sprite.fill((95, 98, 200, 214), special_flags=pg.BLEND_RGBA_MULT)
        return sprite

    @lru_cache(maxsize=128)
    def icon(self, index, size):
        x = (8, 256, 503, 751, 1000, 1251)
        y = (4, 247, 482, 714, 962, 1212)
        i, j = index % 5, index // 5
        cell = self.icons.subsurface((x[i], y[j], x[i+1]-x[i], y[j+1]-y[j]))
        return pg.transform.smoothscale(cell, (size, size))

    def actor(self, canvas, index, x, y, height, left=False, phantom=False):
        sprite = self.sprite(index, height, left, phantom)
        canvas.blit(self.shadow, (x - 109, y - 18))
        canvas.blit(sprite, sprite.get_rect(midbottom=(x, y)))

    @staticmethod
    def motes(canvas, t, count):
        for i in range(count):
            x = int((i*197 + 17*sin(t + i)) % 1280)
            y = int((i*83 - t*(7 + i % 14)) % 400) + 72
            bright = int(180 + 70*sin(2*t + i))
            pg.draw.circle(canvas, (bright, int(bright*.88), int(bright*.65)), (x, y), 1 + (i % 7 == 0))


def emblem(canvas, x, y, size=17, colour="#e2bd7d"):
    pg.draw.circle(canvas, colour, (x, y), size, 2)
    pg.draw.circle(canvas, colour, (x, y), size-5, 1)
    for u, v in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        pg.draw.polygon(canvas, colour, [(x+u*d+v*w, y+v*d+u*w)
                                        for d, w in ((6, 0), (size, 3), (size+9, 0), (size, -3))])
    pg.draw.circle(canvas, colour, (x, y), 2)
