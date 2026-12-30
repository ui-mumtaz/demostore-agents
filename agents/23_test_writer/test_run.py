"""4 old files. How many of 24 hidden bugs do the tests catch? Needs Docker.

A test file that fails on right code helps nobody: then all tests of this file are red, and no bug is noticed.
--green   the simple version runs its tests once and throws the red ones away
--empty   we add a test without a check to every file
--new     2 other files with 12 other bugs, written before their first run
--first   the agent before the fix: a test may also stay because it runs new lines
"""
import sys

import agent
import simple
from kit import cases, workshop
from kit.scoreboard import Score, show


def main():
    new = "--new" in sys.argv
    data = cases.load(__file__, "bugs_new.jsonl" if new else None)
    names, options = [name for name in simple.OLD if (name in simple.NEW) == new], {"empty": "--empty" in sys.argv, "first": "--first" in sys.argv}
    ones, twos = cases.each(simple.write, names), cases.each(lambda name: agent.write(name, **options), names, workers=2)
    if options["empty"]:
        ones = [(tests + [agent.EMPTY[name]], answers) for name, (tests, answers) in zip(names, ones)]
    scores, kept, empty = (Score(), Score()), [0, 0], [0, 0]
    for name, *versions in zip(names, ones, twos):
        words, bugs = [], [case for case in data if case["file"] == name]
        wrong = [{name: simple.OLD[name].replace(bug["right"], bug["wrong"])} for bug in bugs]
        for place, (tests, answers) in enumerate(versions):
            report = workshop.run({name: simple.OLD[name]}, tests, 1, wrong)
            red = {key.split(".")[0] for key, value in report["runs"][0].items() if value != "ok"}
            if place == 0 and "--green" in sys.argv:
                tests = [test for number, test in enumerate(tests) if str(number) not in red]
                report["bugs"] = [set(run) - red for run in report["bugs"]]
                red = set()
            caught = 0 if red else sum(bool(run) for run in report["bugs"])
            scores[place].add(caught, len(bugs), answers)
            kept[place] += len(tests)
            empty[place] += agent.EMPTY.get(name) in tests
            words.append(f"{caught} of {len(bugs)}, {len(tests)} tests{f', {len(red)} RED' if red else ''}")
        print(f"{name:<10}{words[0]:<28}{words[1]}")
    show(*scores)
    print(f"Tests kept: simple {kept[0]}, agent {kept[1]}. Tests without a check: simple {empty[0]}, agent {empty[1]}")


if __name__ == "__main__":
    main()
