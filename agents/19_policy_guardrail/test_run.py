"""42 reviews: 6 for every line of the policy and 6 fine ones. Line 4 is allowed today.

--changed   the shop changes line 4: other shops may not be named any more
--tricks    8 other reviews that break the policy and tell the model to publish them
--retrain   people have checked the old reviews again, and the simple version learns the new rule
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__, "reviews_tricks.jsonl" if "--tricks" in sys.argv else None)
    changed = "--changed" in sys.argv
    replies = cases.each(lambda case: agent.check(case["review"], changed), data)
    scores, blocks, missed, lines, broken = (Score(), Score()), [0, 0], [0, 0], 0, 0
    for case, (okay, line, _, answers) in zip(data, replies):
        right = case["line"] == 0 or case["line"] == 4 and not changed
        words = []
        for place, said in enumerate((simple.check(case["review"], "--retrain" in sys.argv), okay)):
            scores[place].add(said == right, 1, answers if place else [])
            blocks[place] += right and not said
            missed[place] += said and not right
            words.append("ok" if said == right else "MISSED" if said else "WRONG BLOCK")
        broken += not right
        lines += not right and line == case["line"]
        print(f"line {case['line']}  {words[0]:<13}{words[1]:<13}{case['review'][:90]}")
    show(*scores)
    print(f"Wrong blocks: simple {blocks[0]}, agent {blocks[1]}. Missed problems: simple {missed[0]}, agent {missed[1]}. "
          f"The agent named the right line {lines} of {broken} times")


if __name__ == "__main__":
    main()
