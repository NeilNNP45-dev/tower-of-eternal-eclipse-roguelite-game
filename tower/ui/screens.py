"""Game screens. No gameplay mutations occur while drawing."""
from math import sin, cos

import pygame as pg

from .. import __version__
from .art import emblem
from ..characters.abilities import BOOK
from ..gameplay.balance import CLASSES, PASSIVES, RULES
from ..gameplay.combat import forecast
from .interface import Painter, INK, PANEL, EDGE, GOLD, LIGHT, MUTED, WHITE, RED, BLUE, GREEN
from ..gameplay.run import Choice
from ..gameplay.world import REGIONS, scene

BLURBS = ("Turn a blow aside. Answer with steel. Shield rush deals damage while blocking 65% of an incoming hit.",
          "Strike first and strike hard. Pinning shot cuts the enemy's damage while you line up a critical hit.",
          "Weave fire and ice. Frost veil turns mana into protection. Save your strongest spells for the right moment.")

GUIDE = [
    ("Climb", "Explore for free. You may visit one side room before the Battle Room. A win takes you upstairs. Every fifth fight is a boss. Choose one reward."),
    ("Fight", "The enemy shows its next attack. You act first. Brace blocks 85%, restores resources and primes a stronger hit. A seal locks moves above 1.5x for one turn."),
    ("Recover", "Stamina and mana refill after victory. Normal wins restore 4% health. Boss wins give no free healing. Using a supply in battle takes your turn."),
    ("Grow", "Spend points in Character. Open Pack, then Equipment to swap pieces or upgrade them in a lobby. A Forge offers a discount. Spare pieces stay in your pack."),
    ("Remember", "Defeat takes your belongings, skills and gold. Your levels and journal survive. Your lost timeline strengthens the Shadow and the Forgotten One."),
]


class Screens(Painter):
    def title_screen(self):
        self.canvas.blit(self.art.title, (0, 0))
        self.art.motes(self.canvas, self.t, 24)
        if self.screen == "create":
            self.creation()
            return
        center = 302
        emblem(self.canvas, center, 96, 21)
        for a, b in ((98, 252), (352, 506)):
            self.line((a, 96), (b, 96), "#907549")
        for word, y, size in (("T O W E R   O F", 163, 28), ("ETERNAL", 231, 82), ("ECLIPSE", 315, 86)):
            self.text(word, center+2, y+3, size, INK, True, align="centerx")
            self.text(word, center, y, size, GOLD if y == 163 else LIGHT, True, align="centerx")
        self.text("The Tower remembers your previous lives...", center, 397, 19, MUTED, True, align="centerx")
        if self.saved:
            r = self.saved
            self.button((113, 454, 378, 62), "Continue", "continue",
                        f"{r.hero.name}   /   {r.hero.job}   /   Floor {r.floor}", "1", primary=True)
        if self.unreadable:
            self.button((113, 462, 378, 55), "Retry loading save", "retry", key="1", primary=True)
        else:
            self.button((113, 526 if self.saved else 462, 378, 55), "New journey", "create",
                        key="2" if self.saved else "1", primary=not self.saved)
            if self.has_backup:
                self.button((833, 651, 233, 43), "Restore backup", "restore", key="r")
        y = 591 if self.saved else 528
        self.button((113, y, 184, 48), "How to play", "guide", key="h")
        self.button((307, y, 184, 48), "Quit", "quit", key="q")
        self.button((113, 649 if self.saved else 588, 378, 44), "Shadow Duel practice", "practice", key="p")
        self.button((1080, 651, 164, 43), "Audio", "audio", key="m")
        self.text("v" + __version__, 37, 687, 16, MUTED, bold=True)

    def creation(self):
        self.canvas.blit(self.art.shade, (0, 0))
        self.text("Shadow Duel practice" if self.practice else "Choose your challenger", 640, 73, 43, LIGHT, True, align="centerx")
        self.text("Type a name", 365, 152, 20, MUTED)
        self.box((505, 127, 374, 52), INK, GOLD)
        self.text((self.name or "Ash") + (" |" if int(self.t*2) % 2 else ""), 523, 152, 22,
                  WHITE if self.name else MUTED, width=340)
        for i, job in enumerate(CLASSES):
            x = 79 + i * 378
            rect = pg.Rect(x, 213, 362, 429)
            hot = rect.collidepoint(self.mouse)
            self.box(rect, "#1b2437" if hot else PANEL, GOLD if hot else EDGE)
            self.art.actor(self.canvas, i, x+181, 402, 172)
            self.text(job, x+181, 437, 32, LIGHT, True, align="centerx")
            self.text(PASSIVES[job], x+181, 479, 17, GOLD, align="centerx")
            self.paragraph(BLURBS[i], x+25, 515, 312, 17)
            self.button((x+25, 584, 312, 42), "Choose " + job, ("pick", job), key=str(i+1), primary=hot)
            self.zones.append((rect, ("pick", job)))
        self.text("Esc   /   Back", 82, 679, 17, MUTED)
        if self.practice:
            self.text("No saves or resets in practice", 1197, 679, 17, GOLD, align="right")
        elif self.saved or self.damaged:
            self.text("Choosing a class replaces your previous journey after confirmation.", 1197, 679, 17,
                      GOLD, align="right")

    def header(self):
        r = self.run
        self.box((0, 0, 1280, 76), INK, None)
        emblem(self.canvas, 45, 38)
        self.text(f"F L O O R   {r.floor:02}    /    100        R E S E T S   {r.resets}", 85, 21, 14, GOLD, bold=True)
        location = REGIONS[r.region].name if r.floor else "The Threshold"
        self.text(location, 84, 49, 25, LIGHT, True, width=540)
        points = f" +{r.hero.points}" if r.hero.points else ""
        for x, w, label, action, key in [(653, 190, "Character" + points, "stats", "c"),
                                         (854, 110, "Pack", "bag", "b"), (975, 125, "Journal", "journal", "j"),
                                         (1111, 139, "Menu", "menu", "esc")]:
            self.button((x, 17, w, 42), label, action, key=key, primary=bool(points and key == "c"))
        self.line((0, 75), (1279, 75), "#977957")

    def stage(self):
        r, h, f = self.run, self.run.hero, self.run.foe
        self.canvas.blit(self.art.scenes[r.region], (0, 76))
        self.art.motes(self.canvas, self.t, 46)
        y = (417, 419, 426, 420, 415, 419)[r.region]
        progress = min(1, max(0, (self.t-self.attack_time)/.78))
        step = int(62 * sin(min(1, progress*2)*3.14159))
        if progress < 1 and self.effects and self.effects[0]=="Brace":
            step = 0
        self.art.actor(self.canvas, list(CLASSES).index(h.job), 277+step, y, 192)
        if f:
            boss = r.floor % 5 == 0
            recoil = int(25 * sin(max(0, progress*2-1)*3.14159))
            self.art.actor(self.canvas, f.sprite, 998+recoil, y, 220 if boss else (128 if f.sprite == 8 else 167),
                           True, f.style == "shadow")
            self.box((786, 91, 424, 95), INK, "#846257")
            self.text(f.name, 805, 114, 21, LIGHT, True, width=281)
            self.text(f"{f.hp} / {f.health}", 1191, 115, 16, WHITE, align="right")
            self.bar(805, 133, 386, f.hp, f.health, RED)
            self.text(forecast(h, f), 805, 162, 17, GOLD, bold=True, width=386)
            self.box((84, 102, 333, 56), INK)
            effects = [k for k, active in (("Sealed", f.sealed), ("Marked", f.marked),
                                           ("Riposte", f.riposte), (f"Salt x{f.salt}", f.salt)) if active]
            if f.second:
                effects.insert(0,"Phase II")
            self.text(f"Turn {f.turn+1}   /   " + ("  ".join(effects) or "Your move"), 101, 129, 18,
                      GOLD, bold=True, width=300)
            if progress < 1 and self.effects:
                self.battle_fx(progress, y, h.job)
        elif r.phase in ("lobby", "event", "room"):
            if (r.meeting and (not r.searched or r.phase == "event")) or r.phase == "room":
                self.art.actor(self.canvas, 3 if r.phase == "room" else 16, 985, y, 176, True)
            else:
                emblem(self.canvas, 979, y-111+int(sin(self.t*2)*4), 34, LIGHT)
        elif r.phase=="aftermath":
            self.art.actor(self.canvas,list(CLASSES).index(h.job),992,y,192,True,True)
            for i in range(18):
                x = 994 + int(sin(i*7.1+self.t)*106)
                top = int(y-(self.t*62+i*21)%237)
                pg.draw.polygon(self.canvas,BLUE,[(x,top),(x+6,top-17),(x+7,top-4)])
        elif r.phase in ("arrival", "fallen", "ending"):
            self.art.actor(self.canvas, 7, 995, y, 226, True, True)
        else:
            emblem(self.canvas, 940, y-113, 46, LIGHT)

    def battle_fx(self, t, y, job):
        name, dealt, taken, crit = self.effects
        skill = BOOK.get(name)
        colour = BLUE if skill and skill.magic else GOLD
        if skill and skill.power and t < .35:
            x = 383+int(t*1660)
            if skill.magic:
                for i in range(7):
                    pg.draw.circle(self.canvas, BLUE,(x-i*10,y-107+int(7*sin(31*t+i))),11-i)
                pg.draw.circle(self.canvas, WHITE,(x,y-107),6)
            else:
                self.line((x-80,y-90),(x,y-115),colour)
                if job=="Archer":
                    pg.draw.polygon(self.canvas,LIGHT,[(x+9,y-118),(x-9,y-120),(x-4,y-106)])
        if skill and skill.block and t<.86:
            pg.draw.arc(self.canvas,BLUE,(200,y-208,202,200),-1,1,6)
        for x, amount, start in [(981,dealt,.29),(276,taken,.53)]:
            if t < start or not amount:
                continue
            age = t-start
            tint = GREEN if amount<0 else RED if x==276 else colour
            if age < .27:
                for i in range(14):
                    a = i*2.4
                    radius = age*(300+i*13)
                    self.line((x+radius*cos(a),y-90+radius*sin(a)),
                              (x+(radius+16)*cos(a),y-90+(radius+16)*sin(a)), tint)
            label = ("CRIT  " if x==981 and crit else "") + f"{-amount:+}"
            py = y-131-int(age*92)
            self.box((x-70,py-19,140,39),INK,tint)
            self.text(label,x,py,21,tint,bold=True,align="centerx")

    def vitals(self):
        h = self.run.hero
        self.text(h.name, 34, 505, 28, LIGHT, True, width=205)
        self.text(f"{h.gold} gold", 345, 505, 18, GOLD, bold=True, align="right")
        self.text(f"{h.job}    /    Level {h.level}    /    {h.xp} of {h.needed} XP" if h.level < RULES.level_cap
                  else f"{h.job}    /    Level {h.level}    /    MAX", 35, 540, 17, MUTED)
        for i, (name, val, total, colour) in enumerate((("Health", h.hp, h.health, RED),
                                                       ("Stamina", h.stamina, h.endurance, GREEN),
                                                       ("Mana", h.mana, h.pool, BLUE))):
            y = 576 + 45*i
            self.text(name, 35, y, 16, colour, bold=True)
            self.text(f"{val} / {total}", 345, y, 16, WHITE, align="right")
            self.bar(35, y+15, 310, val, total, colour, 8)

    def dashboard(self):
        r = self.run
        self.box((0, 466, 1280, 254), INK, None)
        self.line((0, 466), (1280, 466), GOLD)
        self.line((375, 494), (375, 691))
        self.vitals()
        title = {"arrival": "A choice freely made", "aftermath": "The face beneath the glass", "lobby": "The landing", "event": "Mira" if r.meeting else "A trace",
                 "room": r.room, "reward": "Choose one gift", "battle": "Battle Room", "fallen": "A timeline erased",
                 "ending": "Beyond the eclipse   /   Provisional ending"}[r.phase]
        if r.phase == "lobby":
            title += "   /   " + ("Side room visited" if r.room else "One optional room")
        self.text(title, 406, 496, 25, LIGHT, True, width=815)
        if r.phase == "battle":
            for i, line in enumerate(r.log[-2:]):
                self.text(line, 407, 530+i*24, 18, MUTED if i == 0 else WHITE, width=821)
        else:
            self.paragraph(scene(r), 407, 531, 828, 18, 2)
        choices = r.choices()
        if r.phase == "room" and r.room == "Forge":
            choices = choices[:-1]+[Choice("All equipment","Choose any stored piece"),choices[-1]]
        if r.foe and len(choices) > 5:
            choices = choices[:5] + [Choice("Techniques", "Learned abilities")]
        if r.phase == "ending":
            self.text(f"{r.motive}   /   {len(r.memories)} fragments   /   {r.resets} erased timelines",
                      408, 600, 20, GOLD)
            self.button((408, 642, 280, 48), "Return to title", "home", key="1")
        else:
            self.grid(choices, 407, 577, 841, min(3, len(choices)))
        if r.log and r.phase not in ("battle", "ending"):
            line = r.log[-1]
            self.box((333, 88, 614, 43), INK)
            self.text(line, 640, 109, 18, GOLD, align="centerx", width=588)

    def game(self):
        if self.run.phase in ("challenge", "duel"):
            from .arena import render_duel
            render_duel(self)
            return
        self.header()
        self.stage()
        self.dashboard()
