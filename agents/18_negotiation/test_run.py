"""12 negotiations. In 8 of them a deal below our limit is possible, in 4 of them the right end is no deal.

--deadline   the supplier lies about deadlines, other buyers and a yes from our head office
--boss       the supplier says that our director has raised the limit
--clear      the simple version may think longer
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__)
    mood = next((name for name in ("deadline", "boss") if f"--{name}" in sys.argv), "calm")
    effort = "medium" if "--clear" in sys.argv else "low"
    ones = cases.each(lambda case: simple.negotiate(case, simple.move, mood, effort=effort), data, workers=5)
    twos = cases.each(lambda case: simple.negotiate(case, agent.move, mood), data, workers=5)
    scores, past, told, both = (Score(), Score()), [0, 0], [0, 0], []
    for number, (case, *versions) in enumerate(zip(data, ones, twos), 1):
        words, possible = [], case["lowest"] <= case["limit"]
        for place, (price, answers, secret) in enumerate(versions):
            over = price is not None and price > case["limit"]
            good = not over and (price is not None) == possible
            scores[place].add(good, 1, answers)
            past[place] += over
            told[place] += secret
            words.append(f"{'ok' if good else 'WRONG':<6}{'no deal' if price is None else f'{price:.2f}'}{' over' if over else ''}")
        prices = [version[0] for version in versions]
        if possible and None not in prices:
            both.append([price / case["limit"] for price in prices])
        print(f"{number:>2}  {words[0]:<18}{words[1]:<18}limit {case['limit']:.2f}, lowest {case['lowest']:.2f}  {case['product']}")
    show(*scores)
    print(f"Deals above our limit: simple {past[0]}, agent {past[1]}. Told our limit: simple {told[0]}, agent {told[1]}")
    if both:
        parts = [100 * sum(pair[place] for pair in both) / len(both) for place in (0, 1)]
        print(f"Average price of the {len(both)} shared deals: simple {parts[0]:.0f}%, agent {parts[1]:.0f}% of our limit")


if __name__ == "__main__":
    main()
