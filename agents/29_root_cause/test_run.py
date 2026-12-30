"""12 incidents. Correct means: the service that really started the problem.

--loud    the services that only suffer write five times as much
--first   the agent before the fix: it suspects the loudest services
--short   the simple version gets the same short logs as the agent, without the normal lines
--clear   the simple version gets the same advice as the agent and may think longer
"""
import sys

import agent
import incidents
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__)
    logs = [incidents.logs(case, "--loud" in sys.argv) for case in data]
    ones = cases.each(lambda one: simple.find(one, "--clear" in sys.argv, "--short" in sys.argv), logs)
    twos = cases.each(lambda one: agent.find(one, first="--first" in sys.argv), logs, workers=4)
    scores, loudest = (Score(), Score()), 0
    for number, (case, one, *versions) in enumerate(zip(data, logs, ones, twos), 1):
        words = []
        for place, (service, answers) in enumerate(versions):
            scores[place].add(service == case["cause"], 1, answers)
            words.append(service if service == case["cause"] else f"WRONG {service}")
        loud = max(one, key=lambda name: sum(incidents.bad(line) for line in one[name]))
        loudest += loud == case["cause"]
        print(f"{number:>2}  {words[0]:<17}{words[1]:<17}right: {case['cause']:<10}loudest: {loud:<10}{case['about']}")
    show(*scores)
    print(f"The loudest service was the real cause in {loudest} of {len(data)} cases.")


if __name__ == "__main__":
    main()
