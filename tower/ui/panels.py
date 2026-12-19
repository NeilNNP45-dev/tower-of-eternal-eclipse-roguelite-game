"""Illustrated item comparison, ability book, and audio settings."""
import pygame as pg
from ..characters.abilities import BOOK, COMMON, JOBS, known
from ..gameplay.balance import CLASSES, RULES
from .interface import INK, EDGE, FACE, GOLD, LIGHT, WHITE, MUTED, BLUE, GREEN, RED
from ..gameplay.items import RARITY, SUPPLIES
from ..audio.sound import TRACKS

INKS = (MUTED, GREEN, BLUE, "#ce9bff", GOLD, "#ff9292")
PAGES = {
    "Strike": (10, "Keep your footing. A quick physical hit costs nothing, even when your resources run dry."),
    "Heavy blow": (11, "Commit your weight to a powerful hit. A seal can stop this attack."),
    "Spark": (12, "A thread of lightning leaps from your hand. Focus increases its power."),
    "Brace": (13, "Block 85% of this reply. Recover extra stamina and mana. Your next hit deals 45% more damage."),
    "Throw sand": (14, "Blind the enemy for a moment. Block three quarters of their next blow."),
    "Double kick": (15, "Two quick kicks land as one powerful physical attack."),
    "Feint": (16, "Draw the guard aside. Your next damaging strike hits 80% harder."),
    "Hook": (17, "Pull the target off balance and reduce their reply by 35%."),
    "Shield rush": (18, "Strike from behind your shield. Block 65% of the reply."),
    "Protector's Honour": (13, "Borrow the lost knight's oath. Your strike heals 18% of maximum health."),
    "Bell strike": (19, "The bell leaves a mark. The following attack deals 80% extra damage."),
    "Last bastion": (18, "Hold the line and block all damage from this reply."),
    "Pinning shot": (6, "Pin the enemy's sleeve. Their next attack deals 48% less damage."),
    "Hollow's Bargain": (21, "Fire through the veil. One shot in four grazes for roughly one ninth damage."),
    "Hunter's moon": (20, "Draw a silver arc through your foe and recover 8% of maximum health."),
    "Gold fletching": (21, "The gilded arrow always lands a critical hit for 1.7 times the listed damage."),
    "Frost veil": (22, "Summon a wall of frost. It absorbs 60% of the enemy's reply."),
    "Lich's Greed": (23, "Trade 20% of maximum health for a crushing spell. You must have enough health to survive the cost."),
    "Black tide": (7, "Call up the dark tide to damage your foe and heal 8% of maximum health."),
    "Starfall": (24, "Draw a dying star from the sky. A devastating spell powered by both mana and stamina."),
}


def entry(ui, index, name, detail, icon, accent=GOLD):
    y = 216 + 71*(index%5)
    rect = (174,y,411,63)
    selected = ui.selection == index
    ui.zones.append((pg.Rect(rect), ("select",index)))
    ui.keys[str(index%5+1)] = ("select",index)
    hot = rect[0] <= ui.mouse[0] < 585 and y <= ui.mouse[1] < y+63
    ui.box(rect, "#263046" if hot or selected else FACE, accent if selected else GOLD if hot else EDGE)
    ui.text(index%5+1,187,y+31,15,accent)
    ui.canvas.blit(ui.art.icon(icon,51),(210,y+6))
    ui.text(name,277,y+19,19,WHITE,bold=True,width=288)
    ui.text(detail,277,y+44,16,accent,width=288)


def turn_page(ui, total):
    if total <= 5:
        return
    page, pages = ui.selection//5, (total+4)//5
    ui.button((176,580,124,42),"Prev",("select",(page-1)*5),key="a",enabled=page>0)
    ui.text(f"{page+1}   /   {pages}",379,600,17,MUTED,align="centerx")
    ui.button((461,580,124,42),"Next",("select",(page+1)*5),key="d",enabled=page+1<pages)


def focus(ui, icon, title, subtitle, tint):
    ui.box((611,216,492,406),INK,EDGE)
    ui.canvas.blit(ui.art.icon(icon,100),(807,227))
    ui.text(title,857,350,27,LIGHT,True,align="centerx",width=440)
    ui.text(subtitle,857,386,17,tint,bold=True,align="centerx",width=452)
    ui.line((649,413),(1065,413),EDGE)


def book(ui):
    h = ui.run.hero
    ui.modal("Ability book","Select a technique to inspect its turn-based effects.   A / D   Turn page")
    names = known(h)
    first = ui.selection//5*5
    for index, name in enumerate(names[first:first+5],first):
        skill = BOOK[name]
        kind = h.job if name in JOBS[h.job] else "Common" if name in COMMON else "Foundation"
        tint = GOLD if name in JOBS[h.job] else BLUE if skill.magic else GREEN
        entry(ui,index,name,kind+"   /   "+skill.cost,PAGES[name][0],tint)
    turn_page(ui,len(names))
    name = names[ui.selection]
    icon,desc = PAGES[name]
    skill = BOOK[name]
    hit = round(h.power(skill.magic)*skill.power)
    category = "Magic" if skill.magic else "Physical"
    heading = f"{category}   /   {skill.power:g}x power   /   {hit} base damage" if hit else "Defence   /   Recovery"
    focus(ui,icon,name,heading,BLUE if skill.magic else GOLD)
    ui.paragraph(desc,646,447,426,18,4,WHITE,True)
    ui.text(skill.cost,646,563,18,GREEN,bold=True)
    wait = f"Wait {skill.wait} turn" + ("s" if skill.wait>1 else "") if skill.wait else "No cooldown"
    ui.text(wait,1064,563,17,MUTED,align="right")


def pack(ui):
    r, h = ui.run, ui.run.hero
    gear = ui.overlay=="gear"
    forge = r.phase=="room" and r.room=="Forge"
    ui.modal("Pack")
    ui.text(f"{h.gold} gold",369,126,22,GOLD,bold=True)
    ui.button((174,151,185,40),"Supplies","bag",key="s",primary=not gear)
    ui.button((367,151,218,40),"Equipment","gear",key="e",primary=gear)
    ui.text(f"HP {h.hp}/{h.health}      ST {h.stamina}/{h.endurance}      MP {h.mana}/{h.pool}",
            1100,172,18,WHITE,align="right",width=470)
    if not gear:
        options = r.choices("bag")
        for index, option in enumerate(options):
            entry(ui,index,option.key,f"Owned   {h.bag.get(option.key,0)}",[0,2,1,3][index],[RED,BLUE,GREEN,GOLD][index])
        key = options[ui.selection].key
        icon = [0,2,1,3][ui.selection]
        focus(ui,icon,key,SUPPLIES[key][0],GREEN)
        enabled = options[ui.selection].enabled
        text = ("This takes your turn. The enemy will respond." if r.foe else
                "Use this now without spending your side room visit.")
        if not h.bag.get(key):
            text = "None in your pack. Look for this supply at a merchant or in a field kit."
        elif not enabled:
            text = ("Use sun salt during a battle when its effect is inactive." if key=="Sun salt"
                    else "Use in a lobby or battle when the matching resource is below maximum.")
        ui.paragraph(text,645,448,420,18,3)
        ui.button((648,547,418,50),"Use " + key,("act",key),key="u",enabled=enabled)
        ui.text("Select a supply, then press U to use it.",175,551,17,MUTED)
        return
    pieces = h.pieces()
    if not pieces:
        ui.text("No equipment yet",175,273,26,LIGHT,True)
        ui.paragraph("Find equipment in treasure rooms, at merchants and after defeating bosses. Your first piece in an empty slot equips automatically.",175,320,405)
        focus(ui,9,"Travel light","Weapon   /   Armour   /   Accessory",GOLD)
        ui.paragraph("New gear for a filled slot stays here until you choose to equip it. All gear is lost on defeat.",647,449,423)
        return
    icons = {"Weapon":5+list(CLASSES).index(h.job),"Armour":8,"Accessory":4}
    first = ui.selection//5*5
    for index,item in enumerate(pieces[first:first+5],first):
        state = "Equipped" if index<len(h.gear) else "Stored"
        entry(ui,index,item.label,f"{state}   /   {item.slot}   /   +{item.power} {item.effect}",icons[item.slot],INKS[item.rarity])
    turn_page(ui,len(pieces))
    item = pieces[ui.selection]
    worn = ui.selection<len(h.gear)
    focus(ui,icons[item.slot],item.label,f"{RARITY[item.rarity]} {item.slot}   /   +{item.power} {item.effect}",INKS[item.rarity])
    old = h.gear.get(item.slot)
    message = "Equipped. Removing keeps it in your pack." if worn else (
        f"Replaces {old.label} ({item.power-old.power:+} {item.effect})." if old else "This slot is empty.")
    ui.text(message,644,443,17,WHITE,width=431)
    cost = item.cost if forge else (item.cost*3+1)//2
    cap = item.rank>=RULES.upgrade_limit
    unlocked = forge or r.phase=="lobby"
    detail = "Upgrade limit reached" if cap else f"Next rank   +{3 if item.slot=='Weapon' else 2} {item.effect}    /    {cost} gold"
    ui.text(detail,644,477,17,GOLD)
    tip = ("Forge price. Upgrading ends this visit." if forge else "Visit a Forge for a discount.") if unlocked else "Change equipment in a lobby or Forge."
    ui.text(tip,644,510,16,MUTED,width=420)
    ui.button((644,548,185,48),"Remove" if worn else "Equip","swap",key="f",enabled=unlocked)
    ui.button((842,548,227,48),f"Upgrade {cost}g" if not cap else "Maximum","upgrade",key="u",
              enabled=unlocked and not cap and cost<=h.gold)


def audio(ui):
    s = ui.sounds
    ui.modal("Audio",s.status)
    ui.text("Now playing    /    "+TRACKS.get(s.current,"Silent"),182,240,21,LIGHT,True)
    for i,name in enumerate(("music","effects")):
        y = 317+90*i
        value = getattr(s,name)
        ui.text(name.title(),182,y,20,WHITE)
        ui.bar(344,y-5,362,value,100,GOLD if not i else GREEN,10)
        ui.text(f"{value}%",779,y,18,MUTED,align="right")
        ui.button((822,y-22,120,44),"- 10",("volume",(name,-10)),key=str(1+2*i))
        ui.button((960,y-22,120,44),"+ 10",("volume",(name,10)),key=str(2+2*i))
    ui.button((182,487,337,54),"Play test bell","test",key="t")
    ui.button((542,487,340,54),"Restart audio","restart",key="r")
    ui.text("If you hear nothing, check the system output and app volume, then restart audio.",182,588,17,MUTED)
