"""Ask both versions the same 16 questions. A plan is correct if it is allowed and the cheapest one.

--clear   the simple version may think longer (effort high, or medium with --big)
--big     10 questions about a larger network with 8 warehouses and 20 regions
"""
import sys

import agent
import network
import simple
from kit import cases
from kit.scoreboard import Score, show


def judge(plan, change):
    if plan == "unfinished":
        return "NO ANSWER"
    best = network.solve(change)[1]
    if plan is None or best is None:
        return "ok" if plan is None and best is None else "WRONG: no plan" if plan is None else "WRONG: impossible"
    if network.problems(plan, change):
        return "NOT ALLOWED"
    extra = network.price(plan, change) - best
    return "ok" if extra < 0.5 else f"{extra:.0f} euros too much"


def main():
    data = cases.load(__file__, "network_questions_big.jsonl" if "--big" in sys.argv else None)
    effort = ("medium" if "--big" in sys.argv else "high") if "--clear" in sys.argv else "low"
    both = cases.each(lambda c: (simple.plan(c["question"], effort), agent.plan(c["question"])), data, workers=3)
    one, two = Score(), Score()
    for number, (case, versions) in enumerate(zip(data, both), 1):
        words = []
        for score, (plan, answers, *_) in zip((one, two), versions):
            result = judge(plan, case["change"])
            score.add(result == "ok", 1, answers)
            words.append(result)
        print(f"{number:>2}  simple {words[0]:<20} agent {words[1]:<20} {case['question']}")
    show(one, two)


if __name__ == "__main__":
    main()
