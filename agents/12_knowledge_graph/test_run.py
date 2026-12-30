"""Give both versions the same 16 questions. The answer must have exactly the right names.

--all     the simple version gets all 62 papers, kept in the cache of the provider
--clear   the same, and it may think longer (effort medium)
--first   the agent before the fix: names that look almost the same count as one name
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def same(names, wanted):
    return {name.strip().casefold() for name in names} == {name.casefold() for name in wanted}


def main():
    data, clear = cases.load(__file__), "--clear" in sys.argv
    everything, effort = clear or "--all" in sys.argv, "medium" if clear else "low"
    ones = [simple.solve(data[0]["question"], everything, effort)]
    ones += cases.each(lambda c: simple.solve(c["question"], everything, effort), data[1:], workers=3)
    links, reading = agent.build("--first" in sys.argv)
    twos = cases.each(lambda c: agent.solve(c["question"], links), data, workers=3)
    one, two = Score(), Score()
    for number, (case, left, right) in enumerate(zip(data, ones, twos), 1):
        words = []
        for score, (names, answers, *_) in ((one, left), (two, right)):
            good = same(names, case["answer"])
            score.add(good, 1, answers)
            extra = len({n.casefold() for n in names} - {n.casefold() for n in case["answer"]})
            missing = len(case["answer"]) - len(names) + extra
            words.append("ok" + " " * 24 if good else f"WRONG {missing} missing, {extra} extra".ljust(26))
        print(f"{number:>2}  {' '.join(words)} {case['question']}")
    question = two.cost / len(data)
    for answer in reading:  # reading the papers is part of the price
        two.cost, two.calls = two.cost + answer.cost, two.calls + 1
    show(one, two)
    print(f"The agent read {len(reading)} papers once for ${sum(a.cost for a in reading):.6f}. "
          f"After that, one question costs: simple ${one.cost / len(data):.6f}, agent ${question:.6f}")


if __name__ == "__main__":
    main()
