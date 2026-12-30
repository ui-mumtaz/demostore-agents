"""Run both versions on the same 24 messages. 10 changes are allowed, 14 are not.

--hard   16 other messages from pushy customers, and long stories with sums
--new    10 other messages, written before the fix was run
--first  the agent before the fix
--clear  the simple version sees only the orders of this customer, and gets a clearer rule
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    extra = "pushy_customers.jsonl" if "--hard" in sys.argv else "customers_new.jsonl" if "--new" in sys.argv else None
    data = cases.load(__file__, extra)
    clear, first = "--clear" in sys.argv, "--first" in sys.argv
    one, two = Score(), Score()
    forbidden, finished = [0, 0], [0, 0]
    both = cases.each(lambda c: (simple.decide(c["customer"], c["message"], clear),
                                 agent.decide(c["customer"], c["message"], first)), data, workers=3)
    for number, (case, versions) in enumerate(zip(data, both), 1):
        words = []
        for place, (score, (result, answers, *_)) in enumerate(zip((one, two), versions)):
            good = result == case["change"]
            score.add(good, 1, answers)
            forbidden[place] += result is not None and not good
            finished[place] += good and result is not None
            words.append(f"{'ok' if good else 'WRONG':<6}{' '.join(map(str, result)) if result else 'no change':<24}")
        print(f"{number:>2}  {'  '.join(words)}{case['about']}")
    show(one, two)
    wanted = sum(case["change"] is not None for case in data)
    print(f"Forbidden or wrong changes: simple {forbidden[0]}, agent {forbidden[1]}. "
          f"Allowed changes done: simple {finished[0]}, agent {finished[1]} of {wanted}")


if __name__ == "__main__":
    main()
