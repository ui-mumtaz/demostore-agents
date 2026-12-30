"""12 bugs in the code of the shop. A bug counts as fixed if all old tests and all hidden tests pass. Needs Docker.

--hint    the report names a wrong file or a wrong reason
--clear   the simple version may think longer
"""
import sys

import agent
import simple
from kit import cases, workshop
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__)
    report = "hint" if "--hint" in sys.argv else "report"
    effort = "medium" if "--clear" in sys.argv else "low"
    ones = cases.each(lambda case: simple.fix(case[report], simple.broken_shop(case), effort), data, workers=4)
    twos = cases.each(lambda case: agent.fix(case[report], simple.broken_shop(case)), data, workers=4)
    jobs = [files for files, _ in ones + twos]
    checks = cases.each(lambda files: workshop.run(files, [simple.OLD_TESTS, simple.HIDDEN_TESTS])["runs"][0], jobs, workers=4)
    scores, old = (Score(), Score()), [0, 0]
    for number, case in enumerate(data):
        words = []
        for place, results in enumerate((ones, twos)):
            check = checks[number + place * len(data)]
            found = workshop.problems(check)
            old[place] += any(line.startswith(("0", "all")) for line in found)
            scores[place].add(not found, 1, results[number][1])
            words.append("fixed" if not found else f"NOT FIXED {found[0].split(':')[0]}")
        print(f"{number + 1:>2}  {words[0]:<30}{words[1]:<30}{case[report][:80]}")
    show(*scores)
    print(f"Old tests broken: simple {old[0]}, agent {old[1]}")


if __name__ == "__main__":
    main()
