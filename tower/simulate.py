"""Reproducible local balance probe. No dependency on legacy AutoBot files."""
import argparse
from collections import Counter
from statistics import mean

from .abilities import BOOK
from .balance import CLASSES
from .combat import incoming, estimate
from .run import Run


def play_duel(run):
    """Simple sparring policy, using the same per-frame inputs as the client."""
    for _ in range(7200):
        d = run.duel
        p, enemy = d.fighters
        gap = abs(p.x - enemy.x)
        keys = set()
        if not p.move and not p.stun:
            if gap > 190:
                if p.mana >= 9:
                    keys.add("u")
                elif p.stamina >= 8:
                    keys.add("l")
                else:
                    keys.add("d" if p.x < enemy.x else "a")
            elif gap > 135:
                keys.add("d" if p.x < enemy.x else "a")
                if p.stamina >= 7:
                    keys.add("j")
            else:
                keys.add("k" if p.chain == 2 and p.stamina >= 8 else "j")
        run.step_duel(keys)
        if not run.duel:
            return
    raise RuntimeError("Duel stalled")


def decide(run):
    h, f = run.hero, run.foe
    options = [c.key for c in run.choices() if c.enabled]
    ratio = h.hp / h.health
    if run.phase == "lobby":
        if h.points:
            order = {"Knight": ["Might", "Vitality", "Might", "Guard"],
                     "Archer": ["Might", "Guard", "Vitality", "Might"],
                     "Mage": ["Focus", "Guard", "Vitality", "Focus"]}[h.job]
            return order[sum(h.spent) % len(order)], "stats"
        if ratio < .48 and h.bag.get("Red phial"):
            return "Red phial", "bag"
        for name in ("Speak to Mira", "Sanctuary" if ratio < .82 else "",
                     "Treasure Room", "Forge", "Merchant", "Training Chamber",
                     "Special Event Room", "Ability Chamber", "Library", "Battle Room"):
            if name in options:
                return name, "main"
    if run.phase == "battle":
        danger = incoming(h, f, f.intent)
        def score(key):
            skill = BOOK[key]
            hit = estimate(h, f, skill)
            if skill.effect == "risk":
                hit *= .78
            if skill.effect == "crit":
                hit *= 1.7
            if skill.effect == "greed":
                hit -= h.health * .22
            if hit >= f.hp:
                return 10000 - skill.mana - skill.stamina
            if skill.effect in ("heal", "leech") and ratio < .85:
                hit += .18 * h.health
            return hit + max(0, danger) * skill.block * 2
        return max(options, key=score), "main"
    if run.phase in ("reward", "room"):
        if run.phase == "reward" and ratio < .55:
            return "Full healing", "main"
        if run.lesson in options:
            return run.lesson, "main"
        gear = run.gift
        if gear.name in options and gear.power > h.bonus(gear.slot):
            return gear.name, "main"
        for key in ("Red phial", "Coin purse", "Full healing"):
            if key in options:
                return key, "main"
    if run.phase == "aftermath":
        return "Let it go", "main"
    return options[0], "main"


def simulate(job, seed, limit=6):
    run = Run.new("Agent", job, seed)
    deaths, moves = [], Counter()
    for _ in range(16000):
        if run.phase == "ending" or run.resets >= limit:
            break
        if run.phase == "fallen":
            deaths.append(run.last)
        if run.duel:
            play_duel(run)
            continue
        if run.phase == "lobby":
            for i, item in enumerate(run.hero.pieces()):
                if item.power > run.hero.bonus(item.slot):
                    run.equipment(i)
                    break
        action, view = decide(run)
        if run.foe:
            moves[action] += 1
        run.act(action, view)
    else:
        raise RuntimeError(f"Stalled at {run.floor} as {job}")
    return run, deaths, moves


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", type=int, default=10)
    args = parser.parse_args()
    for job in CLASSES:
        trials = [simulate(job, i) for i in range(args.n)]
        print(job, "clears", sum(r.phase == "ending" for r, _, _ in trials),
              "mean resets", mean(r.resets for r, _, _ in trials),
              "mean level", mean(r.hero.level for r, _, _ in trials),
              "deaths", Counter(f for _, d, _ in trials for f in d).most_common(6),
              "moves", sum((m for _, _, m in trials), Counter()).most_common())


if __name__ == "__main__":
    main()
