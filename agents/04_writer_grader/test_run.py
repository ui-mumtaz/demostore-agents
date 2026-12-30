"""Write the same 10 product texts with both versions. 8 rules each: 80 checks, counted in code.

--first   the agent before the fix
--new     10 other products, chosen before the fix was run
--clear   both versions get one more sentence in the prompt, about counting
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def work(case):
    system = simple.CLEAR if "--clear" in sys.argv else simple.SYSTEM
    return simple.write(case["sheet"], system), agent.write(case, first="--first" in sys.argv, system=system)


def main():
    data = cases.load(__file__, "writer_new_products.jsonl" if "--new" in sys.argv else None)
    one, two = Score(), Score()
    clean = [0, 0]
    stopped = 0
    for case, (first, second) in zip(data, cases.each(work, data, workers=3)):
        words = []
        for place, (score, (text, answers, *_)) in enumerate(zip((one, two), (first, second))):
            broken = simple.broken_rules(text, case["must_have"])
            score.add(8 - len(broken), 8, answers)
            clean[place] += not broken
            words.append(f"{len(text.split())} words, broken: {broken or 'none'}")
        stopped += not second[2]
        print(f"{case['name']:<16}simple {words[0]:<28}agent {words[1]:<28}{len(second[1])} calls")
    show(one, two)
    print(f"Texts without a broken rule: simple {clean[0]}, agent {clean[1]}. Sent to a person: {stopped}")


if __name__ == "__main__":
    main()
