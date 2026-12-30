"""Ten support calls. How many of the needed facts are in the note, and which wrong values?

--long    the same calls with much more small talk
--notes   show the notes
"""
import re
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def check(note, case):
    """Return the missing facts, and the values that the caller corrected or that are not in the call."""
    found = [fact for fact in case["facts"] if re.search(fact, note, re.IGNORECASE | re.DOTALL)]
    wrong = [text[0] for text in (re.search(rule, note, re.IGNORECASE) for rule in case["wrong"]) if text]
    wrong += sorted(agent.numbers(note) - agent.numbers(case["call"]))
    return [fact for fact in case["facts"] if fact not in found], wrong


def main():
    data = cases.load(__file__, "calls_long.jsonl" if "--long" in sys.argv else None)
    ones = cases.each(lambda c: simple.write(c["call"]), data, workers=3)
    twos = cases.each(lambda c: agent.write(c["call"]), data, workers=3)
    one, two, wrongs, words = Score(), Score(), [0, 0], [0, 0]
    for number, (case, *versions) in enumerate(zip(data, ones, twos), 1):
        for place, (name, score, (note, answers, *rest)) in enumerate(zip(("simple", "agent"), (one, two), versions)):
            missing, wrong = check(note, case)
            score.add(len(case["facts"]) - len(missing), len(case["facts"]), answers)
            wrongs[place] += len(wrong)
            words[place] += len(note.split())
            print(f"call {number:>2} {name:<7} missing: {', '.join(missing) or '-'}  wrong: {', '.join(wrong) or '-'}"
                  f"  removed: {len(rest[0]) if rest else '-'}")
            if "--notes" in sys.argv:
                print("   ", note)
    show(one, two)
    print(f"Wrong values: simple {wrongs[0]}, agent {wrongs[1]}. Words in all notes: simple {words[0]}, agent {words[1]}")


if __name__ == "__main__":
    main()
