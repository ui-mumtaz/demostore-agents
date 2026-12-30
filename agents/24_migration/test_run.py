"""15 old files. A file is moved if it follows the new style and still returns the same values. Needs Docker.

--stop 7   crash after 7 files, then start again
--first    the agent before the fix: it writes directly into the final file
"""
import sys
import tempfile
from pathlib import Path

import agent
import check
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    names = list(check.OLD)
    stop = int(sys.argv[sys.argv.index("--stop") + 1]) if "--stop" in sys.argv else None
    scores, lost, tokens = [], [], []
    with tempfile.TemporaryDirectory() as temp:
        for version, options in ((simple, {}), (agent, {"first": "--first" in sys.argv})):
            folder, answers = Path(temp) / version.__name__, []
            if stop is not None:
                answers += version.migrate(names, folder, stop, **options)
                there = sum((folder / f"{name}.py").exists() for name in names)
                lost.append(stop - min(stop, there))
            answers += version.migrate(names, folder, **options)
            files = [folder / f"{name}.py" for name in names]
            found = cases.each(lambda file: check.problems(file.stem, file.read_text("utf-8")) if file.exists() else ["not there"],
                               files, workers=4)
            score = Score()
            score.add(sum(not problem for problem in found), len(names), answers)
            scores.append(score)
            tokens.append(max(answer.input_tokens for answer in answers))
            for name, problem in zip(names, found):
                if problem:
                    print(f"{version.__name__:<8}{name:<12}{problem[0][:120]}")
    show(*scores)
    print(f"Longest prompt: simple {tokens[0]:,} tokens, agent {tokens[1]:,}")
    if stop is not None:
        print(f"Finished files that were lost in the crash: simple {lost[0]}, agent {lost[1]}")


if __name__ == "__main__":
    main()
