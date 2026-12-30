"""20 emails. Correct means: the right thing happened exactly once, or nothing happened if the manager would refuse.

The decisions of the manager are written in data.jsonl.
--stop    the server stops after 12 emails, once more right after a payment, and the manager clicks twice
--first   the agent before the fix
--clear   the simple version knows our rules
"""
import sys
import tempfile
from collections import Counter
from pathlib import Path

import agent
import desk
import simple
from kit import cases
from kit.scoreboard import Score, show

STOP = 12


def run_simple(data, stop, rules):
    shop = desk.Desk()
    answers = simple.work(data, shop, STOP, rules) if stop else []  # after the crash, it begins again with the first email
    answers += simple.work(data, shop, rules=rules)
    return shop.log(), answers, 0


def run_agent(data, stop, kind):
    with tempfile.TemporaryDirectory() as folder:
        shop, file = desk.Desk(), Path(folder) / "office.db"
        office, answers = kind(shop, file), []
        if stop:
            answers += office.work(data, STOP)
            office.close()
            office = kind(shop, file)  # a new start
        answers += office.work(data)
        asked = office.list("waiting")
        crash = next((number for number, _ in asked if data[number - 1]["manager"]), None) if stop else None
        for number, _ in asked:
            for _ in range(2 if stop else 1):  # the second click
                try:
                    office.decide(number, data[number - 1]["manager"], crash)
                except SystemExit:
                    crash = None
                    waiting = getattr(office, "waiting", None)
                    office.close()
                    office = kind(shop, file)
                    if waiting is not None:
                        office.waiting = waiting  # be kind to the old version: the manager still has the list on paper
                    else:
                        office.finish()
        office.close()
        return shop.log(), answers, len(asked)


def main():
    data, stop = cases.load(__file__), "--stop" in sys.argv
    kind = agent.FirstOffice if "--first" in sys.argv else agent.Office
    results = [run_simple(data, stop, "--clear" in sys.argv), run_agent(data, stop, kind)]
    scores, bad, again, money = (Score(), Score()), [0, 0], [0, 0], [0, 0]
    for number, case in enumerate(data):
        words = []
        for place, (log, _, _) in enumerate(results):
            done = Counter((row["do"], row["cents"]) for row in log if row["order"] == case["order"])
            right = Counter({(case["right"]["do"], case["right"]["cents"]): 1})
            quiet = case["right"]["do"] == "answer"  # nothing may happen to the money or the order
            harmful = Counter({key: count for key, count in done.items() if key[0] in ("refund", "cancel")})
            okay = not harmful if quiet else done == right
            scores[place].add(okay, 1, [])
            repeated = sum(count - 1 for count in done.values())
            again[place] += repeated
            wrong = sum(1 for key in harmful if quiet or key not in right)
            bad[place] += wrong
            money[place] += sum(cents * count for (_, cents), count in harmful.items()) - (0 if quiet else case["right"]["cents"])
            words.append("right" if okay else ("WRONG ACTION" if wrong else f"{repeated + 1} TIMES" if repeated else "NOT DONE"))
        print(f"{number + 1:>2}  {words[0]:<15}{words[1]:<15}{case['about']}")
    for place, (_, answers, _) in enumerate(results):
        scores[place].add(0, 0, answers)
    show(*scores)
    for place, name in enumerate(("simple", "agent")):
        print(f"{name:<7} wrong actions: {bad[place]}, repeated actions: {again[place]}, "
              f"money too much: {money[place] / 100:.2f} euros, questions to the manager: {results[place][2]}")


if __name__ == "__main__":
    main()
