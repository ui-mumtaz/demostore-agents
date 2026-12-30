"""Give both versions the same 24 questions. For 6 of them, the handbook has no answer.

--new           12 other questions
--last          12 other questions, used while we tried two fixes
--words         12 other questions in the words of customers, written before the final fix was run
--first         the agent before the fix
--more          the simple version gets 8 pages instead of 3
--all           the simple version gets all 40 pages, kept in the cache of the provider
--clear         the same with the list of contents, and a rule for missing pages
--remove P-14   take pages out: now "I don't know" is the correct answer for their questions
"""
import re
import sys

import agent
import handbook
import simple
from kit import cases
from kit.scoreboard import Score, show


def correct(data, case):
    """Right answer, or a clear "I don't know" if no page has the answer."""
    there = case["answer"] and case["pages"][0] in handbook.PAGES
    if not there:
        return not data["known"]
    return data["known"] and bool(re.search(case["answer"], data["answer"], re.IGNORECASE))


def main():
    extra = next((f"policy_questions_{name}.jsonl" for name in ("new", "last", "words") if f"--{name}" in sys.argv), None)
    data = cases.load(__file__, extra)
    count, everything = 8 if "--more" in sys.argv else 3, "--all" in sys.argv or "--clear" in sys.argv
    clear, quiet = "--clear" in sys.argv, lambda *_: None
    first = [simple.solve(data[0]["question"], count, everything, None, clear)]  # the first question fills the cache
    ones = first + cases.each(lambda c: simple.solve(c["question"], count, everything, None, clear), data[1:], workers=3)
    twos = cases.each(lambda c: agent.solve(c["question"], "--first" in sys.argv, quiet), data, workers=3)
    scores, tokens, sources, invented = (Score(), Score()), [0, 0], [0, 0], [0, 0]
    for number, (case, *versions) in enumerate(zip(data, ones, twos), 1):
        words = []
        for place, (reply, answers) in enumerate(versions):
            good = correct(reply, case)
            scores[place].add(good, 1, answers)
            tokens[place] += sum(answer.input_tokens for answer in answers)
            known = case["answer"] and case["pages"][0] in handbook.PAGES
            sources[place] += bool(known and good and case["pages"][0] in reply["pages"])
            invented[place] += bool(not known and reply["known"])
            said = reply["answer"] if reply["known"] else "I don't know"
            words.append(f"{'ok' if good else 'WRONG':<6}{said[:34]:<35}")
        print(f"{number:>2}  {' '.join(words)} {case['question'][:60]}")
    show(*scores)
    print(f"Right page named: simple {sources[0]}, agent {sources[1]}. "
          f"Answered without a rule: simple {invented[0]}, agent {invented[1]}. "
          f"Input tokens: simple {tokens[0]:,}, agent {tokens[1]:,}")


if __name__ == "__main__":
    main()
