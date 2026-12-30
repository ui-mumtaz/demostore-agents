"""10 customers with 3 messages each. Every message needs one action, and the topic changes on the way.

--new      6 other customers who do not say clearly what they want
--wrong    triage always picks a wrong team first (we break it)
--first    the agent before the fix: a team cannot give the customer back
--clear    the simple version may think longer
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__, "handoffs_new.jsonl" if "--new" in sys.argv else None)
    options = {"wrong": "--wrong" in sys.argv, "first": "--first" in sys.argv}
    effort = "medium" if "--clear" in sys.argv else "low"
    ones = cases.each(lambda case: simple.conversation(case, simple.turn, effort=effort), data, workers=5)
    twos = cases.each(lambda case: simple.conversation(case, agent.turn, **options), data, workers=5)
    scores, back, tokens = (Score(), Score()), 0, [0, 0]
    for number, (case, *versions) in enumerate(zip(data, ones, twos), 1):
        for place, right in enumerate(case["actions"]):
            words = []
            for side, version in enumerate(versions):
                reply, answers = version[place]
                good = [reply["action"], reply["order"]] == right
                scores[side].add(good, 1, answers)
                tokens[side] += sum(answer.input_tokens for answer in answers)
                back += side and len(answers) > 2
                words.append("ok" if good else f"WRONG {reply['action']} {reply['order']}")
            print(f"{number:>2}.{place + 1}  {words[0]:<32}{words[1]:<32}{' '.join(right)}: {case['messages'][place][:50]}")
    show(*scores)
    print(f"Input tokens for one message: simple {tokens[0] // scores[0].total:,}, agent {tokens[1] // scores[0].total:,}. "
          f"Messages that came back to triage: {back}")


if __name__ == "__main__":
    main()
