"""Resolve exactly one player action, then one surviving opponent's reply."""
from ..characters.abilities import BOOK, known
from .balance import RULES
from ..characters.enemies import FORCE, MAGIC
from .items import SUPPLIES


def locked(hero, foe, action):
    if action in SUPPLIES:
        if not hero.bag.get(action):
            return "Empty"
        if action == "Sun salt" and (not foe or foe.salt):
            return "Combat only" if not foe else "Active"
        if {"Red phial": hero.hp == hero.health, "Blue phial": hero.mana == hero.pool,
            "Green phial": hero.stamina == hero.endurance}.get(action):
            return "Full"
        return ""
    if not foe or action not in known(hero):
        return "Unknown"
    skill = BOOK[action]
    if foe.sealed and skill.power > 1.5:
        return "Sealed"
    if foe.cooldowns.get(action):
        return f"Wait {foe.cooldowns[action]} turn(s)"
    if hero.stamina < skill.stamina or hero.mana < skill.mana:
        return "Need " + skill.cost
    if skill.effect == "greed" and hero.hp <= int(.20 * hero.health):
        return "Low health"
    return ""


def use(hero, foe, action):
    if action not in SUPPLIES or locked(hero, foe, action):
        raise ValueError("Unavailable supply")
    hero.bag[action] -= 1
    if action == "Red phial":
        hero.heal(round(hero.health * .42))
    elif action == "Green phial":
        hero.stamina = hero.endurance
    elif action == "Blue phial":
        hero.mana = hero.pool
    else:
        foe.salt = 2


def incoming(hero, foe, move):
    # True shot already includes the guaranteed critical multiplier.
    guard = hero.guard * (.58 if move in MAGIC else 1)
    reduction = RULES.guard_scale / (RULES.guard_scale + guard)
    if hero.job == "Knight":
        reduction *= .9
    return round(foe.power * (2.15 if move=="Collect" else FORCE[move]) * (1 if move == "Mercy" else reduction))


def forecast(hero, foe):
    move = foe.intent
    harm = incoming(hero, foe, move)
    text = {"Collect": f"{harm}  /  Brace to mark him", "Mercy": f"+{-harm} HP, seals strong moves", "Miss": "Will miss",
            "True shot": f"{harm} guaranteed crit", "Wind up": "Crush follows",
            "Seal": f"{harm} + seal", "Frost": f"{harm} + mana drain",
            "Entangle": f"{harm} + stamina drain", "Siphon": f"{harm} + leech"}
    return move + "   /   " + text.get(move, f"{harm} " + ("magic" if move in MAGIC else "physical"))


def estimate(hero, foe, skill):
    return round(hero.power(skill.magic) * skill.power * (1.8 if foe.marked else 1)
                 * (1.5 if foe.salt else 1) * (1.45 if foe.riposte else 1))


def resolve(hero, foe, action, rng):
    if locked(hero, foe, action):
        raise ValueError("Illegal action")
    move = foe.intent
    foe.cooldowns = {k: v - 1 for k, v in foe.cooldowns.items() if v > 1}
    foe.sealed = False
    block = 0
    line = action
    if action in SUPPLIES:
        use(hero, foe, action)
    else:
        skill = BOOK[action]
        block = skill.block
        hero.stamina -= skill.stamina
        hero.mana -= skill.mana
        if skill.wait:
            foe.cooldowns[action] = skill.wait
        if skill.effect == "brace":
            hero.mana += 9
            hero.stamina += 10
            foe.riposte = True
        else:
            hit = estimate(hero, foe, skill)
            foe.riposte = False
            foe.salt = max(0, foe.salt - 1)
            foe.marked = skill.effect == "mark"
            if skill.effect == "risk" and rng.random() < .25:
                hit = max(1, hit // 9)
                line += " grazed"
            elif skill.effect == "crit" or rng.random() < hero.crit:
                hit = round(hit * 1.7)
                line += " crit"
            foe.hp = max(0, foe.hp - hit)
            line += f"  -{hit}"
            if skill.effect in ("heal", "leech"):
                line += f"  +{hero.heal(round(hero.health * (.18 if skill.effect == 'heal' else .08)))} HP"
            if skill.effect == "greed":
                hero.hp -= int(.20 * hero.health)

    if not foe.hp:
        return line
    crossed = foe.hp * 2 <= foe.health
    harm = incoming(hero, foe, move)
    if harm < 0:
        reply = f"Mercy +{hero.heal(-harm)} HP"
    else:
        harm = round(harm * (1 - block))
        hero.hp = max(0, hero.hp - harm)
        reply = f"{move}  -{harm}"
    if move == "Collect" and action == "Brace":
        foe.marked = True
        reply += " / debt reversed"
    elif move in ("Mercy", "Seal"):
        foe.sealed = True
        reply += " / seal"
    elif move == "Siphon":
        foe.hp = min(foe.health, foe.hp + harm // 2)
    elif move == "Entangle":
        hero.stamina = max(0, hero.stamina - 9)
    elif move == "Frost":
        hero.mana = max(0, hero.mana - 9)
    hero.stamina = min(hero.endurance, hero.stamina + RULES.stamina_regen)
    hero.mana = min(hero.pool, hero.mana + RULES.mana_regen)
    foe.turn += 1
    if not foe.second and crossed:
        if foe.name in ("Thorn Matriarch", "The Tithe Collector"):
            foe.second = foe.turn
    return line + "   /   " + reply
