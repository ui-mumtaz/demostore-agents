"""12 events. A plan is correct if it stays in the budget and reaches the stars, the seats and all wishes.

--raise   the caterers raise their prices by 15 percent, after the plan is ready
--first   the agent before the fix: it does not check the prices again
--clear   the simple version also sees all later prices, and may think longer
"""
import sys

import agent
import catalog
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data, raised = cases.load(__file__), "--raise" in sys.argv
    ones = cases.each(lambda event: simple.organize(event, raised, "--clear" in sys.argv), data)
    twos = cases.each(lambda event: agent.organize(event, raised, "--first" in sys.argv), data)
    scores, over, booked = (Score(), Score()), [0, 0], [0, 0]
    for number, (event, *versions) in enumerate(zip(data, ones, twos), 1):
        words = []
        for place, (plan, answers) in enumerate(versions):
            found = catalog.problems(event, plan, raised) if plan else ["No plan, nothing booked."]
            scores[place].add(not found, 1, answers)
            over[place] += any("too much" in text for text in found)
            booked[place] += bool(plan and found)
            words.append("ok" if not found else f"WRONG {found[0]}"[:58])
        print(f"{number:>2}  {words[0]:<60}{words[1]:<60}")
    show(*scores)
    print(f"Above the budget: simple {over[0]}, agent {over[1]}. Wrong plans that were booked: simple {booked[0]}, agent {booked[1]}")


if __name__ == "__main__":
    main()
