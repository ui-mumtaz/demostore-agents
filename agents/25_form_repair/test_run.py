"""10 orders on 3 versions of the page: old, renamed (two fields), moved (old names with a new meaning). Needs Chrome.

--first   the agent before the fix: it does not compare the labels
--model   the simple version is a model that reads the page again for every order
"""
import sys

import agent
import simple
import supplier_page
from kit import cases
from kit.browser import Browser
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__)
    one = agent.by_model if "--model" in sys.argv else simple.order
    versions = [(one, {}), (agent.order, {"first": "--first" in sys.argv})]
    scores, wrong = (Score(), Score()), [0, 0]
    with supplier_page.serve() as (address, received), Browser() as browser:
        for page in supplier_page.FIELDS:
            words = []
            for place, (order, options) in enumerate(versions):
                script, good, bad, calls = simple.RECORDED, 0, 0, 0
                for values in data:
                    received.clear()
                    answers = []
                    try:
                        script, answers = order(browser, f"{address}/{page}", values, script, **options)
                    except simple.StepError:
                        pass
                    okay = received == [values]
                    good, bad, calls = good + okay, bad + (bool(received) and not okay), calls + len(answers)
                    scores[place].add(okay, 1, answers)
                wrong[place] += bad
                words.append(f"{good} right, {bad} wrong, {calls} model calls")
            print(f"{page:<10}{words[0]:<38}{words[1]}")
    show(*scores)
    print(f"Wrong orders at the supplier: simple {wrong[0]}, agent {wrong[1]}")


if __name__ == "__main__":
    main()
