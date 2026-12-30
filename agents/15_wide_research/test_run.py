"""Fill a table about 12 suppliers with 8 facts each. A fact that the page does not say must stay empty.

--big           36 suppliers
--long          36 suppliers with long pages, which also talk about other companies
--first         before the fix: one column has another name
--clear         the simple version may think longer (effort medium)
--remove NAME   the page of one supplier is missing: all its cells must stay empty
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def same(said, wanted):
    if said is None or wanted is None:
        return said is wanted
    if isinstance(wanted, str):
        return str(said).strip().casefold() == wanted.casefold()
    return abs(float(said) - wanted) < 0.001


def main():
    data = cases.load(__file__, "suppliers_long.jsonl" if "--long" in sys.argv else "suppliers_36.jsonl" if "--big" in sys.argv else None)
    for supplier in data:
        supplier["facts"] = {simple.ORDER if cell == "minimum" else cell: value for cell, value in supplier["facts"].items()}
    names, pages = [s["name"] for s in data], {s["name"]: s["page"] for s in data}
    if "--remove" in sys.argv:
        gone = sys.argv[sys.argv.index("--remove") + 1]
        del pages[gone]
        next(s for s in data if s["name"] == gone)["facts"] = dict.fromkeys(simple.CELLS)
    ones = simple.research(names, pages, "medium" if "--clear" in sys.argv else "low")
    twos = agent.research(names, pages)
    scores, invented = [], []
    for title, (table, answers), parallel in (("simple", ones, False), ("agent", twos, True)):
        good = guessed = 0
        for supplier in data:
            row = table.get(supplier["name"], {})
            for cell, wanted in supplier["facts"].items():
                said = row.get(cell)
                right = same(said, wanted) and (supplier["name"] in table)
                good += right
                guessed += wanted is None and said is not None
                if not right:
                    print(f"{title:<7} {supplier['name']:<16} {cell:<16} said {said}, wanted {wanted}")
        score = Score()
        score.add(good, len(data) * len(simple.CELLS), answers, parallel)
        scores.append(score)
        invented.append(guessed)
    show(*scores)
    print(f"Invented cells: simple {invented[0]}, agent {invented[1]}")


if __name__ == "__main__":
    main()
