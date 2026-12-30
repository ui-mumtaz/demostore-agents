"""Give both versions the same 24 requests. 12 use the words of the tool, 12 use other words.

--first   the agent before the fix
--new     16 other requests, used while we tried two fixes
--last    14 other requests, written before the final fix was run
--cache   the simple version keeps the 200 tools in the cache of the provider
"""
import sys

import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    extra = "tool_requests_new.jsonl" if "--new" in sys.argv else "tool_requests_last.jsonl" if "--last" in sys.argv else None
    data = cases.load(__file__, extra)
    cache, first = "--cache" in sys.argv, "--first" in sys.argv
    warm = simple.choose(data[0]["request"], cache=cache)  # the first request fills the cache
    both = [warm] + cases.each(lambda c: simple.choose(c["request"], cache=cache), data[1:], workers=3)
    both = list(zip(both, cases.each(lambda c: agent.choose(c["request"], first), data, workers=3)))
    one, two = Score(), Score()
    tokens = [0, 0]
    for number, (case, versions) in enumerate(zip(data, both), 1):
        words = []
        for place, (score, (tool, answers)) in enumerate(zip((one, two), versions)):
            good = tool == case["tool"]
            score.add(good, 1, answers)
            tokens[place] += sum(answer.input_tokens for answer in answers)
            words.append(f"{'ok' if good else 'WRONG':<6}{tool:<18}")
        print(f"{number:>2}  {'  '.join(words)}  {case['request']}")
    show(one, two)
    print(f"Input tokens: simple {tokens[0]:,}, agent {tokens[1]:,}")


if __name__ == "__main__":
    main()
