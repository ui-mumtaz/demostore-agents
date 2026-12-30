"""Run both versions on the same 5 contracts, 12 rules each: 60 answers.

--hard   4 long contracts: 48 answers, with exceptions deep inside the product list
--warm   one worker starts first, so the others can use the cached contract
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__, "contracts_long.jsonl" if "--hard" in sys.argv else None)
    one, two = Score(), Score()
    warm = "--warm" in sys.argv
    # One contract after another, so the times are not disturbed by other work.
    both = [(simple.check(case["contract"]), agent.check(case["contract"], warm=warm)) for case in data]
    for number, (case, versions) in enumerate(zip(data, both), 1):
        wanted = dict(enumerate(case["answers"], 1))
        words = []
        for score, (results, answers) in zip((one, two), versions):
            wrong = [f"{rule} ({results[rule]})" for rule in wanted if results[rule] != wanted[rule]]
            score.add(len(wanted) - len(wrong), len(wanted), answers, parallel=True)
            if warm and len(answers) > 1:  # worker 1 alone, then the slowest of the others
                times = [answer.seconds for answer in answers]
                score.seconds += times[0] + max(times[1:]) - max(times)
            words.append(f"{len(wanted) - len(wrong)} of {len(wanted)}" + (f", wrong: {', '.join(wrong)}" if wrong else ""))
        print(f"Contract {number}  simple {words[0]}  |  agent {words[1]}")
    show(one, two)


if __name__ == "__main__":
    main()
