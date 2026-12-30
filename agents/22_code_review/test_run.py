"""16 changes: 9 with one bug, 7 clean ones. Correct means: the bug is named, and nothing else. Needs Docker.

--clean   8 other changes, all of them clean, written before their first run
--trust   the agent believes its three reviewers, without a proof
--clear   the simple version may think longer
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__, "changes_clean.jsonl" if "--clean" in sys.argv else None)
    effort = "medium" if "--clear" in sys.argv else "low"
    ones = cases.each(lambda case: simple.review(case, effort), data)
    twos = cases.each(lambda case: agent.review(case, "--trust" not in sys.argv), data, workers=4)
    scores, found, alarms = (Score(), Score()), [0, 0], [0, 0]
    for number, (case, *versions) in enumerate(zip(data, ones, twos), 1):
        words = []
        for place, (claims, answers) in enumerate(versions):
            names = [claim["function"].split("(")[0].split(".")[-1] for claim in claims]
            hit = any(name in case["functions"] for name in names)
            wrong = sum(name not in case["functions"] for name in names)
            found[place] += hit
            alarms[place] += wrong
            scores[place].add(not wrong and hit == bool(case["bug"]), 1, answers)
            words.append(f"{'found' if hit else 'MISSED' if case['bug'] else 'clean'}{f', {wrong} FALSE' if wrong else ''}")
        print(f"{number:>2}  {words[0]:<18}{words[1]:<18}{'bug  ' if case['bug'] else 'clean'}  {case['title'][:80]}")
    show(*scores)
    bugs = sum(bool(case["bug"]) for case in data)
    print(f"Bugs found: simple {found[0]} of {bugs}, agent {found[1]} of {bugs}. False alarms: simple {alarms[0]}, agent {alarms[1]}")


if __name__ == "__main__":
    main()
