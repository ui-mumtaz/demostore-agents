"""Run both versions on the same 15 invoices. Five of them have a real mistake.

--hard   10 long invoices with 40 to 60 lines, five with one small mistake
--new    10 other long invoices, all with a discount, written before the fix was run
--first  the agent before the fix
--clear  both versions get one more sentence in the prompt, about the minus sign
--once   the agent without the second reading
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def right(case, result, record):
    """A good invoice must be saved with the right numbers. A bad one must go to a person."""
    if case["result"] == "person" or result == "person":
        return result == case["result"]
    amounts = [round(line["amount"], 2) for line in record["lines"]]
    return (record["number"], round(record["total"], 2), amounts) == (case["number"], case["total"], case["amounts"])


def main():
    extra = "invoices_long.jsonl" if "--hard" in sys.argv else "invoices_new.jsonl" if "--new" in sys.argv else None
    data = cases.load(__file__, extra)
    first = "--first" in sys.argv
    system = simple.CLEAR if "--clear" in sys.argv else simple.SYSTEM
    one, two = Score(), Score()
    saved_wrong = [0, 0]
    both = cases.each(lambda case: (simple.process(case["invoice"], system), agent.process(case["invoice"], first, system, "--once" in sys.argv)), data)
    for number, (case, versions) in enumerate(zip(data, both), 1):
        words = []
        for place, (score, (result, record, answers)) in enumerate(zip((one, two), versions)):
            good = right(case, result, record)
            score.add(good, 1, answers)
            saved_wrong[place] += result == "save" and not good
            words.append(f"{'ok' if good else 'WRONG':<6}{result:<7}")
        print(f"{number:>2}  {'  '.join(words)}  {case['about']}")
    show(one, two)
    print(f"Wrong records saved: simple {saved_wrong[0]}, agent {saved_wrong[1]}")


if __name__ == "__main__":
    main()
