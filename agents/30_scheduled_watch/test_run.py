"""60 mornings with real public notices. Correct means: we were warned exactly once.

--skip    two mornings are missing, and two run twice
--first   the agent before the fix: it remembers only the time of its last run
--clear   the simple version uses the day when a notice was listed, not the day when it was published
"""
import sys
import tempfile
from collections import Counter
from pathlib import Path

import agent
import simple
from kit.scoreboard import Score, show


def main():
    skip, scores, lines = "--skip" in sys.argv, (Score(), Score()), []
    field = "listed" if "--clear" in sys.argv else "published"
    wanted = [notice for notice in simple.NOTICES if simple.ours(notice)]
    results = []
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "state.json"
        for place in range(2):
            counts, answers = Counter(), []
            for now in simple.mornings(skip):
                if place == 0:
                    warnings = simple.run(now, None, field)
                else:  # every morning is a new start of the program: only the file is left
                    state = agent.load(file)
                    warnings = agent.run(now, state, "--first" in sys.argv, lambda new: agent.save(file, new))
                    agent.save(file, state)
                counts.update(number for number, _ in warnings)
                answers += [answer for _, answer in warnings]
            results.append(counts)
            scores[place].add(sum(counts[notice["id"]] == 1 for notice in wanted), len(wanted), answers)
    for notice in wanted:
        words = [{0: "MISSED", 1: "once"}.get(counts[notice["id"]], f"{counts[notice['id']]} TIMES") for counts in results]
        print(f"{words[0]:<9}{words[1]:<9}{notice['package']:<8}published {notice['published'][:10]}, listed {notice['listed'][:10]}  {notice['severity']}")
    show(*scores)
    for name, counts in zip(("simple", "agent"), results):
        print(f"{name:<7} missed: {sum(counts[notice['id']] == 0 for notice in wanted)}, "
              f"repeated: {sum(max(0, count - 1) for count in counts.values())}")


if __name__ == "__main__":
    main()
