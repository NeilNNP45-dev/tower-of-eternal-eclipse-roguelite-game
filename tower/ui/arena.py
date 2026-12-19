"""Articulated silhouettes and real-time HUD for the mirror fight."""
from math import sin, cos, pi, atan2, acos
import pygame as pg

from ..characters.abilities import BOOK
from ..gameplay.duel import move_for
from .panels import PAGES
from .interface import INK, LIGHT, WHITE, GOLD, RED, BLUE, MUTED, GREEN

GROUND = 575
ACCENT = {"Knight": "#ffb068", "Archer": "#85ffdc", "Mage": "#8fd4ff"}
ROSE = "#ff597b"


def joint(a, b, length, bend):
    """Two-link elbow or knee between a socket and a planted foot or hand."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    angle = atan2(dy, dx) + bend * acos(min(1, (dx*dx+dy*dy)**.5/(2*length)))
    return a[0]+length*cos(angle), a[1]+length*sin(angle)


def fighter(canvas, actor, job, t, shadow=False):
    p = actor
    dark = "#090716" if shadow else "#111428"
    mid = "#21132e" if shadow else "#2b3655"
    steel = "#3a1f49" if shadow else "#566484"
    trim = ROSE if shadow else ACCENT[job]
    cloth = "#220d2b" if shadow else {"Knight": "#962840", "Mage": "#503688", "Archer": "#10605a"}[job]
    if p.flash > 7:
        mid, steel = trim, WHITE
    face = p.facing
    x, y = p.x, GROUND-p.y
    move = p.move
    swing = power = 0
    if move:
        spec = move_for(move)
        power = min(1, p.age/spec.windup)
        swing = max(0, 1 - abs(p.age-spec.windup)/(spec.windup if p.age < spec.windup else spec.length-spec.windup))
        swing = swing**1.55
    low = p.crouch or move == "Sweep" or p.dodge
    kick = move in ("Sweep", "Flying kick")
    walk = sin(p.stride) if p.walking else 0
    lean = (16 if low else 7) + 21*swing - (19 if p.stun else 0)
    lift = (56 if low else 0) + abs(walk)*6 + sin(3*t)*2
    hip = (0, -94+lift)
    neck = (lean, hip[1]-64+(17 if low else 0))
    angle = (1-p.dodge/16)*2*pi*p.roll_dir if p.dodge else 0
    def xy(pt):
        u, v = pt[0]*face, pt[1]
        if angle:
            u, v = u*cos(angle)-(v+54)*sin(angle), u*sin(angle)+(v+54)*cos(angle)-54
        return round(x+u), round(y+v)
    def poly(col, *points):
        pg.draw.polygon(canvas, col, [xy(a) for a in points])
    def line(col, a, b, w=2):
        pg.draw.line(canvas, col, xy(a), xy(b), w)
    def dot(col, pos, radius):
        pg.draw.circle(canvas, col, xy(pos), radius)
    def limb(a, b, wide, narrow, fill):
        theta = atan2(b[1]-a[1], b[0]-a[0])
        u, v = sin(theta), -cos(theta)
        points = [(z[0]+u*r, z[1]+v*r) for z, r in ((a, wide), (b, narrow), (b,-narrow), (a,-wide))]
        poly(fill, *points)
        line(steel, points[0], points[1])
        dot(fill, b, max(1, int(narrow)-1))

    # Overlapping pennants trail the moving shoulder.
    sx, sy = neck
    for k in range(3):
        tail = -101-19*k-(28 if p.walking else 0)
        drop = sy+49+19*k+12*sin(5*t+k)
        poly(dark if k==2 else cloth, (sx,sy), (-54,sy+19+k*8), (tail+12,drop-14),
             (tail-9,drop), (tail+35,drop-6), (-57,drop+5), (0,sy+38))
    line(trim, (sx-6,sy+2), (-57,sy+20))
    if job == "Archer":
        for i in range(3):
            line(dark, (-3,sy+39), (-49-i*7,sy-20+i*5), 4)
            line(steel, (-41-i*7,sy-10+i*5), (-49-i*7,sy-20+i*5), 6)
    for side in (-1, 1):
        foot = (side*(38+walk*23), -7-max(0, side*cos(p.stride))*17*bool(p.walking))
        if p.y:
            foot = (side*39-15, -39+side*15)
        if kick and side == 1:
            foot = (47+78*swing, -17 if move=="Sweep" else -65-23*swing)
        knee = joint(hip, foot, 54, -1)
        limb(hip, knee, 16, 12, dark)
        limb(knee, foot, 13, 8, mid if side==1 else dark)
        dot(dark, knee, 12)
        line(steel, (knee[0]-6,knee[1]-7),(knee[0]+10,knee[1]-5))
        fx, fy = foot
        poly(dark, (fx-8,fy-8), (fx+7,fy-5), (fx+22,fy+3), (fx+20,fy+7), (fx-9,fy+7))

    # Robe, breastplate, belt and articulated arms.
    poly(dark, (sx-27,sy), (sx+23,sy+4), (18,hip[1]+8), (-26,hip[1]+12))
    poly(mid, (sx-9,sy+7), (sx+20,sy+5), (sx+12,sy+37), (0,hip[1]-10))
    hem = min(-10, hip[1]+(77 if job=="Mage" else 36))
    poly(dark, (-19,hip[1]-8),(16,hip[1]),(25,hem-11),(-3,hem-25),(-51,hem),(-68,hem-13))
    poly(cloth, (-14,hip[1]),(0,hip[1]),(-37,hem-9),(-54,hem))
    line(steel, (-22,hip[1]-4), (17,hip[1]-4), 6)
    dot(trim, (8,hip[1]-5), 4)
    for side in (-1,1):
        shoulder = (sx+side*14,sy+13)
        reach = swing if not kick else 0
        hand = (sx+29+side*11+reach*51, sy+41-side*9-16*reach)
        if p.guard:
            hand = (sx+27+side*9,sy+8+side*11)
        elif move and move_for(move).shot:
            hand = (sx+31+side*29, sy+14)
        elbow = joint(shoulder, hand, 37, 1)
        limb(shoulder, elbow, 13, 10, dark)
        limb(elbow, hand, 12, 8, mid)
        dot(dark, shoulder, 16)
        poly(steel, (shoulder[0]-17,sy+16), (shoulder[0]-9,sy-1),
             (shoulder[0]+8,sy-2), (shoulder[0]+16,sy+11), (shoulder[0],sy+6))
        hx, hy = hand
        if side == -1 and job == "Knight":
            poly(mid,(hx-18,hy-24),(hx+12,hy-30),(hx+24,hy-18),(hx+18,hy+22),(hx,hy+41),(hx-17,hy+20))
            line(trim,(hx-15,hy-22),(hx+12,hy-28),3)
            dot(steel,hand,7)
        if side == 1:
            if job == "Mage":
                end = (hx+13+43*reach,hy-92+32*reach)
                line(dark,(hx-19-38*reach,hy+80),end,7)
                dot(mid,end,15)
                dot(trim,end,9)
                dot(WHITE,end,4)
            elif job == "Archer" and (move=="Volley" or move in ("Pinning shot","Hollow's Bargain","Hunter's moon","Gold fletching")):
                bow = [(hx-26+29*cos(a/10),hy+62*sin(a/10)) for a in range(-14,15)]
                pg.draw.lines(canvas, dark, False, [xy(pt) for pt in bow], 5)
                line(trim,bow[0],(hx-61,hy))
                line(trim,bow[-1],(hx-61,hy))
            else:
                theta = -1.05 + 1.2*reach - (.8 if move and power<1 and not kick else 0)
                length = 81 if job=="Knight" else 45
                tip = (hx+length*cos(theta), hy+length*sin(theta))
                limb(hand,tip,7,1,steel)
                line(trim,hand,tip,2)
                line(dark,(hx-12*sin(theta),hy+12*cos(theta)),(hx+12*sin(theta),hy-12*cos(theta)),5)
        dot(dark,hand,9)

    dot(dark,(sx,sy-16),21)
    if job=="Knight":
        poly(mid,(sx-22,sy-15),(sx-15,sy-37),(sx+4,sy-42),(sx+21,sy-28),(sx+21,sy-6),(sx+10,sy+1))
        poly(cloth,(sx,sy-37),(sx-14,sy-56),(sx-43,sy-53),(sx-65,sy-28),(sx-31,sy-41))
        line(dark,(sx-6,sy-24),(sx+24,sy-21),9)
        for n in range(3):
            line(dark,(sx+8+5*n,sy-14),(sx+9+5*n,sy-5))
    else:
        poly(mid,(sx-28,sy+1),(sx-29,sy-29),(sx-7,sy-48),(sx+15,sy-39),(sx+26,sy-22),(sx-1,sy-24),(sx-13,sy))
        if job=="Mage":
            poly(cloth,(sx-56,sy-22),(sx-24,sy-36),(sx-29,sy-58),(sx-60,sy-58),
                 (sx-20,sy-74),(sx+12,sy-50),(sx+25,sy-35),(sx+55,sy-25),(sx-4,sy-18))
            line(trim,(sx-22,sy-36),(sx+23,sy-35))
    line(trim,(sx+9,sy-19),(sx+21,sy-21),4)
    line(cloth,(sx-19,sy-5),(sx+19,sy),9)
    if p.guard or p.ward:
        center = xy((0,-102))
        pg.draw.arc(canvas, trim, (center[0]-89, center[1]-109,178,208),
                    -.99 if face==1 else pi-.99, .99 if face==1 else pi+.99, 5)
    if move and swing>.5 and not move_for(move).shot:
        trail = [(151*cos(i/16), -100+82*sin(i/16)+(47 if kick else 0)) for i in range(-19,10)]
        pg.draw.lines(canvas, trim, False, [xy(a) for a in trail], 4)
    if p.flash:
        for i in range(9):
            a = i*2.4
            length = 12+4*(10-p.flash)
            line(LIGHT,(24+length*cos(a),-103+length*sin(a)),(24+length*1.45*cos(a),-103+length*1.45*sin(a)),3)


def render_duel(ui):
    r, art, canvas = ui.run, ui.art, ui.canvas
    h, duel = r.hero, r.duel
    canvas.blit(art.arena, (0,0))
    art.motes(canvas, ui.t, 47)
    if r.phase == "challenge":
        if not ui.practice:
            art.actor(canvas,7,110,GROUND,195,False,True)
            art.actor(canvas,7,1170,GROUND,195,True,True)
        ui.box((218, 74, 844, 560), INK, GOLD)
        ui.text("S H A D O W   D U E L",640,124,32,GOLD,True,align="centerx")
        if ui.practice:
            line = "Practice against your reflection. No changes to your journey."
        elif r.last and not r.duels_won:
            line = f"‘Floor {r.last}, {h.name}. Did you think I let that life go to waste?’"
        else:
            line = ("‘You know the rules so well. Let me take them away.’",
                    "‘Again. This time, watch which of you moves first.’",
                    "‘You carry my gifts so willingly. Show me what they have taught you.’")[r.duels_won%3]
        ui.text(line,640,178,21,LIGHT,True,align="centerx",width=785)
        for i,(a,b) in enumerate([("A / D   Move     W   Jump     S   Duck","Shift   Block just before impact to parry"),
                                    ("J   Light     K   Heavy     L   Ranged","Forward + J   Lunge      S + K   Sweep"),
                                    ("U   Magic     I   Technique","W then K   Flying kick"),
                                    ("Q / E   Change technique","J, J, K   Three-hit finisher"),
                                    ("Space   Dodge    Esc   Pause","A parry boosts your next hit")]):
            ui.text(a,257,244+43*i,18,WHITE)
            ui.text(b,643,244+43*i,18,MUTED)
        note = ("All class techniques unlocked here. Q and E cycle them." if ui.practice else
                "Defeat resets your timeline." if r.duels_won else "Your first duel has free retries.")
        ui.text(note,640,486,19,GREEN if not r.duels_won else RED,align="centerx")
        if r.log:
            ui.text(r.log[-1],640,526,16,MUTED,align="centerx",width=770)
        ui.button((444,553,392,55),"Begin duel",("act","Begin duel"),key="1",primary=True)
        ui.keys[" "] = ("act","Begin duel")
        return
    for i,p in enumerate(duel.fighters):
        tint = ROSE if i else ACCENT[h.job]
        canvas.blit(art.shadow,(int(p.x)-109,GROUND-17))
        fighter(canvas,p,h.job,duel.tick/60,i==1)
        if p.caption_time:
            ui.text(p.caption,int(p.x),max(156,int(GROUND-p.y)-262+p.caption_time//2),22,INK,
                    bold=True,align="centerx",width=148)
        x = 31 if not i else 813
        ui.box((x,25,436,116), INK, tint)
        ui.text("Remnant" if i else h.name, x+17,51,24,tint,True,width=257)
        ui.text(f"{p.hp} / {h.health} HP", x+418,51,17,LIGHT,align="right")
        ui.bar(x+18,74,400,p.hp,h.health,RED,11)
        ui.bar(x+18,95,193,max(0,p.stamina),h.endurance,GREEN,6)
        ui.bar(x+225,95,193,p.mana,h.pool,BLUE,6)
        ui.text(p.move or ("Guard" if p.guard else h.job),x+18,121,16,WHITE)
        ui.text(f"{int(p.stamina)} ST    {int(p.mana)} MP",x+418,121,15,MUTED,align="right")
    for s in duel.shots:
        x,y = int(s.x),int(GROUND-s.y)
        colour = ROSE if s.source else ACCENT[h.job]
        if h.job=="Archer" and s.move!="Spark":
            sign = 1 if s.speed>0 else -1
            pg.draw.line(canvas,colour,(x-80*sign,y),(x,y),4)
            pg.draw.polygon(canvas,LIGHT,[(x+9*sign,y),(x-13*sign,y-7),(x-8*sign,y),(x-13*sign,y+7)])
            for dy in (-8,8):
                pg.draw.line(canvas,colour,(x-61*sign,y),(x-79*sign,y+dy),4)
        else:
            pg.draw.line(canvas,colour,(x-int(4*s.speed),y),(x,y),5)
            pg.draw.circle(canvas,colour,(x,y),11)
            pg.draw.circle(canvas,LIGHT,(x,y),6)
    p = duel.fighters[0]
    ui.box((0,610,1280,110), INK, None)
    ui.line((0,610),(1280,610),GOLD)
    ui.text("A D   Move     W   Jump     S   Duck     Shift   Block     Space   Dodge",32,642,18,WHITE)
    ui.text("J   Light       K   Heavy       L   Ranged       U   Magic       Esc   Pause",32,684,18,MUTED)
    ui.line((714,631),(714,701))
    name = duel.skills[p.selected]
    canvas.blit(art.icon(PAGES[name][0],72),(737,630))
    ui.text("Q / E   Cycle       I   " + name,829,641,19,GOLD,bold=True,width=426)
    status = f"Ready in {p.cooldown/60:.1f}s" if p.cooldown else "Ready"
    target = "Ranged" if move_for(name).shot else "Close"
    ui.text(f"{status}   /   {BOOK[name].cost}   /   {target}",829,682,18,BLUE)
    if p.chain and not p.stun:
        ui.box((514,114,252,37),INK,GOLD)
        ui.text("J    >    J    >    K" if p.chain==1 else "J    J    >    K   Finisher",640,132,18,GOLD,bold=True,align="centerx")
    if ui.countdown > 0:
        ui.box((581,272,118,108),INK,GOLD)
        ui.text(str(int(ui.countdown)+1),640,324,57,LIGHT,True,align="centerx")


