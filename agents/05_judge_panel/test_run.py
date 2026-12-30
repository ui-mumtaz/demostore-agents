"""Judge the same 20 pairs with both versions.

--swap   break it: show every pair to the single judge a second time, with A and B exchanged
--hard   12 harder pairs: dates, sums and small differences
--equal  12 pairs where both replies are equally good
--naive  a judge without our policy, only "which one is better?"
--forced a judge that must say A or B, never "equal"
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def options():
    system = simple.NAIVE if "--naive" in sys.argv else simple.SYSTEM
    return system, simple.FORCED if "--forced" in sys.argv else simple.SCHEMA


def swap(data):
    def both(case):
        turned = {**case, "a": case["b"], "b": case["a"]}
        first, second = simple.decide(case, *options())[0], simple.decide(turned, *options())[0]
        return first, {"A": "B", "B": "A"}.get(second, second)

    changed = 0
    for number, (first, second) in enumerate(cases.each(both, data), 1):
        if first != second:
            changed += 1
            print(f"Pair {number}: first {first}, after the swap {second}")
    print(f"The single judge changed its mind on {changed} of {len(data)} pairs.")


def main():
    extra = "pairs_hard.jsonl" if "--hard" in sys.argv else "pairs_equal.jsonl" if "--equal" in sys.argv else None
    data = cases.load(__file__, extra)
    if "--swap" in sys.argv:
        return swap(data)
    one, two = Score(), Score()
    wrong, person = [0, 0], [0, 0]
    # One pair after another, so the times are not disturbed by other work.
    both = [(simple.decide(case, *options()), agent.decide(case, *options())) for case in data]
    for number, (case, versions) in enumerate(zip(data, both), 1):
        words = []
        for place, (score, (result, answers, *_)) in enumerate(zip((one, two), versions)):
            good = result == case["better"]
            score.add(good, 1, answers, parallel=True)
            person[place] += result == "person"
            wrong[place] += not good and result != "person"
            words.append(f"{'ok' if good else 'WRONG' if result != 'person' else 'asks':<6}{result:<7}")
        print(f"{number:>2}  {'  '.join(words)}  wanted {case['better']:<7} {case['about']}")
    show(one, two)
    print(f"Wrong verdicts: simple {wrong[0]}, agent {wrong[1]}. To a person: simple {person[0]}, agent {person[1]}")


if __name__ == "__main__":
    main()
