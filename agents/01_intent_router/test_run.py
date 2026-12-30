"""Run both versions on the same 20 messages.

--first       the agent before the fix
--limit 0.2   break it: let the classifier decide when it is much less sure
--new         20 other messages, written before the fix was made
"""
import argparse
import json
import time
from pathlib import Path

import agent
import simple
from kit.scoreboard import Score, show


def add(score, teams, wanted, answer, extra_seconds=0.0):
    score.total += 1
    score.correct += teams == sorted(wanted)
    score.seconds += extra_seconds
    if answer:
        score.calls += 1
        score.cost += answer.cost
        score.seconds += answer.seconds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=float)
    parser.add_argument("--first", action="store_true")
    parser.add_argument("--new", action="store_true")
    args = parser.parse_args()
    limit, fixed = args.limit, not args.first
    file = agent.DATA / "router_new_messages.jsonl" if args.new else Path(__file__).parent / "data.jsonl"
    cases = [json.loads(line) for line in file.open(encoding="utf-8")]
    used = agent.train(fixed)[1] if limit is None else limit
    print(f"Limit: {used:.2f}")

    one, two = Score(), Score()
    alone = wrong_alone = 0
    for case in cases:
        teams, answer = simple.route(case["message"])
        add(one, teams, case["teams"], answer)
        left = "ok" if teams == sorted(case["teams"]) else "WRONG"

        start = time.perf_counter()
        teams, answer, sure = agent.route(case["message"], limit, fixed)
        waited = 0.0 if answer else time.perf_counter() - start
        add(two, teams, case["teams"], answer, waited)
        right = "ok" if teams == sorted(case["teams"]) else "WRONG"
        if answer is None:
            alone += 1
            wrong_alone += right == "WRONG"
        print(f"{left:<6}{right:<6}{sure:.2f} {'model' if answer else 'alone'}  {case['message'][:60]}")

    show(one, two)
    print(f"The classifier decided {alone} messages alone and got {wrong_alone} wrong.")


if __name__ == "__main__":
    main()
