"""Ask both versions the same 12 questions about 600 delivery records.

--cache   the simple version keeps the records in the cache of the provider
--clear   the same, and the simple version may think longer (effort medium)
--small   8 questions about 40 records only
"""
import re
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def same(answer, wanted):
    """Compare numbers as numbers, and names in any order."""
    def clean(text):
        text = re.sub(r"€|euros?|kg", "", str(text or ""))
        text = re.sub(r"(?<=\d),(?=\d{3}(\D|$))", "", text)  # 1,445.48 is 1445.48
        parts = [part.strip().strip(".").lower() for part in text.split(",")]
        try:
            return [round(float(part), 2) for part in parts]
        except ValueError:
            return sorted(parts)
    return clean(answer) == clean(wanted)


def main():
    data = cases.load(__file__, "deliveries_small.jsonl" if "--small" in sys.argv else None)
    clear = "--clear" in sys.argv
    cache, effort = clear or "--cache" in sys.argv, "medium" if clear else "low"
    first = simple.solve(data[0]["question"], cache, effort)  # the first request fills the cache
    left = [first] + cases.each(lambda c: simple.solve(c["question"], cache, effort), data[1:], workers=3)
    right = cases.each(lambda c: agent.solve(c["question"]), data, workers=3)
    one, two = Score(), Score()
    tokens = [0, 0]
    for number, (case, *versions) in enumerate(zip(data, left, right), 1):
        words = []
        for place, (score, (result, answers)) in enumerate(zip((one, two), versions)):
            good = same(result, case["answer"])
            score.add(good, 1, answers)
            tokens[place] += sum(answer.input_tokens for answer in answers)
            words.append(f"{'ok' if good else 'WRONG':<6}{str(result)[:24]:<25}")
        print(f"{number:>2}  {' '.join(words)} wanted {case['answer']:<24} {case['question']}")
    show(one, two)
    print(f"Input tokens: simple {tokens[0]:,}, agent {tokens[1]:,}")


if __name__ == "__main__":
    main()
