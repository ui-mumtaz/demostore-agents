"""Ask both versions the same 20 questions. The right answers come from queries that we wrote ourselves.

--clear   both versions also get a list of the stored codes
--new     10 other questions that use other words than the database
"""
import sys

import agent
import shop
import simple
from kit import cases
from kit.scoreboard import Score, show


def same(rows, wanted):
    """Compare the values only. Column names and row order do not matter, 1 cent of rounding is fine."""
    def clean(table):
        return sorted(sorted(f"{value:.2f}" if isinstance(value, (int, float)) else str(value) for value in row)
                      for row in table or [["nothing"]])
    return clean(rows) == clean(wanted)


def main():
    data = cases.load(__file__, "sales_questions_new.jsonl" if "--new" in sys.argv else None)
    clear = "--clear" in sys.argv
    system = agent.SYSTEM.replace(simple.SYSTEM, simple.CLEAR) if clear else agent.SYSTEM
    shop.run("SELECT 1")  # build the database once, before the threads start
    both = cases.each(lambda c: (simple.solve(c["question"], simple.CLEAR if clear else simple.SYSTEM),
                                 agent.solve(c["question"], system)), data, workers=3)
    one, two = Score(), Score()
    for number, (case, versions) in enumerate(zip(data, both), 1):
        wanted = shop.run(case["sql"])
        words = []
        for score, (rows, answers, _) in zip((one, two), versions):
            good = same(rows, wanted)
            score.add(good, 1, answers)
            words.append("ok   " if good else "WRONG")
        print(f"{number:>2}  simple {words[0]}  agent {words[1]} {len(versions[1][1])} calls  {case['question']}")
    show(one, two)


if __name__ == "__main__":
    main()
