"""Two customers, 40 old chats each, 24 questions. Some facts change, and some were never said.

--cache   the simple version keeps the old chats in the cache of the provider
--new     12 other questions, written before the fix was run
--first   the agent before the fix: it only looks into the memory
"""
import re
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def correct(data, case):
    if not case["answer"]:
        return not data["known"]
    said = data["answer"]
    return (data["known"] and bool(re.search(case["answer"], said, re.IGNORECASE))
            and not (case["wrong"] and re.search(case["wrong"], said, re.IGNORECASE)))


def main():
    data = cases.load(__file__, "memory_questions_new.jsonl" if "--new" in sys.argv else None)
    cache = "--cache" in sys.argv
    starts = [data[0], data[-1]]  # the first question about each customer fills the cache
    cases.each(lambda c: simple.solve(c["customer"], c["question"], cache), starts)
    ones = cases.each(lambda c: simple.solve(c["customer"], c["question"], cache), data, workers=3)
    people = list(simple.CHATS)
    built = dict(zip(people, cases.each(agent.remember, people)))
    twos = cases.each(lambda c: agent.solve(c["customer"], c["question"], built[c["customer"]][0], "--first" in sys.argv),
                      data, workers=3)
    scores, tokens = (Score(), Score()), [0, 0]
    for number, (case, *versions) in enumerate(zip(data, ones, twos), 1):
        words = []
        for place, (reply, answers) in enumerate(versions):
            good = correct(reply, case)
            scores[place].add(good, 1, answers)
            tokens[place] += sum(answer.input_tokens for answer in answers)
            words.append(f"{'ok' if good else 'WRONG':<6}{(reply['answer'] if reply['known'] else 'I do not know')[:32]:<33}")
        print(f"{number:>2}  {' '.join(words)} {case['kind']}: {case['question']}")
    writing = [answer for _, answers in built.values() for answer in answers]
    price, question = sum(answer.cost for answer in writing), scores[1].cost / len(data)
    scores[1].cost, scores[1].calls = scores[1].cost + price, scores[1].calls + len(writing)
    show(*scores)
    print(f"Input tokens for one question: simple {tokens[0] // len(data):,}, agent {tokens[1] // len(data):,}")
    print(f"The agent read {len(writing)} chats once for ${price:.6f}. "
          f"After that, one question costs: simple ${scores[0].cost / len(data):.6f}, agent ${question:.6f}")


if __name__ == "__main__":
    main()
