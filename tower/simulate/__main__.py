"""Run with python -m tower.simulate."""
import argparse
from collections import Counter
from statistics import mean

from ..gameplay.balance import CLASSES
from .policy import simulate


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
