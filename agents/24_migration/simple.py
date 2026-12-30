"""Simple version: one long session moves all files, and saves them at the end."""
import argparse
from pathlib import Path

import check
from kit import llm

WORK = Path(__file__).parent.parent.parent / "work/24_migration"
SYSTEM = f"""You move old Python files of DemoStore to our new style. Return the complete new file.

{check.STYLE}"""
SCHEMA = {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"], "additionalProperties": False}


def migrate(names, folder, stop=None, log=lambda *_: None):
    """One conversation for all files: every call sees everything before. Return the model answers."""
    talk, new, answers = "", {}, []
    for number, name in enumerate(names):
        if number == stop:
            log("CRASH")
            return answers
        answer = llm.ask(SYSTEM, f"{talk}OLD FILE {name}.py\n{check.OLD[name]}", SCHEMA, 8000)
        answers.append(answer)
        new[name] = answer.data["code"]
        talk += f"OLD FILE {name}.py\n{check.OLD[name]}\nNEW FILE {name}.py\n{new[name]}\n\n"
        log(f"{number + 1:>2}. {name}: in memory  ({answer.input_tokens:,} input tokens)")
    folder.mkdir(parents=True, exist_ok=True)
    for name, code in new.items():
        (folder / f"{name}.py").write_text(code, "utf-8", newline="\n")
    log("All files saved.")
    return answers


def main(migrate):
    parser = argparse.ArgumentParser()
    parser.add_argument("--new", action="store_true", help="start again from zero")
    parser.add_argument("--stop", type=int, help="crash after so many files")
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    folder = WORK / Path(migrate.__globals__["__file__"]).stem
    if args.new:
        for name in check.OLD:  # only our own files
            for file in (folder / f"{name}.py", folder / f"{name}.tmp"):
                file.unlink(missing_ok=True)
    extra = {"first": True} if args.first else {}
    migrate(list(check.OLD), folder, args.stop, print, **extra)
    saved = sum((folder / f"{name}.py").exists() for name in check.OLD)
    print(f"{saved} of {len(check.OLD)} files are saved.")


if __name__ == "__main__":
    main(migrate)
