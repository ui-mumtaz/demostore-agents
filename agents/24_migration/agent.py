"""Agent version: a fresh session for every file, a check by code, and every finished file is saved at once."""
import os

import check
import simple
from kit import llm

TRIES = 3


def move(name):
    """Move one file, and repair it until the check is green. Return the code (or None) and the model answers."""
    text, answers = f"OLD FILE {name}.py\n{check.OLD[name]}", []
    for _ in range(TRIES):
        answer = llm.ask(simple.SYSTEM, text, simple.SCHEMA, 8000)
        answers.append(answer)
        found = check.problems(name, answer.data["code"])
        if not found:
            return answer.data["code"], answers
        text += f"\n\nYOUR NEW FILE\n{answer.data['code']}\n\nPROBLEMS\n" + "\n".join(found)
    return None, answers


def migrate(names, folder, stop=None, log=lambda *_: None, first=False):
    """Skip every file that is saved already. Return the model answers of this run."""
    folder.mkdir(parents=True, exist_ok=True)
    answers, moved = [], 0
    for number, name in enumerate(names, 1):
        file = folder / f"{name}.py"
        if file.exists():
            log(f"{number:>2}. {name}: already done")
            continue
        code, mine = move(name)
        answers += mine
        if code is None:
            log(f"{number:>2}. {name}: NOT MOVED, a person must look at it")
            continue
        draft = file if first else file.with_suffix(".tmp")
        if moved == stop:  # the worst moment for a crash: in the middle of writing
            draft.write_text(code[:len(code) // 2], "utf-8", newline="\n")
            log(f"{number:>2}. {name}: CRASH while saving")
            return answers
        draft.write_text(code, "utf-8", newline="\n")
        os.replace(draft, file)  # the new name appears only when the whole file is written
        moved += 1
        log(f"{number:>2}. {name}: checked and saved  ({len(mine)} {'try' if len(mine) == 1 else 'tries'})")
    return answers


if __name__ == "__main__":
    simple.main(migrate)
