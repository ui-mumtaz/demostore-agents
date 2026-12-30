"""Simple version: one prompt with the report and the code. The model returns the repaired files."""
import argparse
from pathlib import Path

from kit import cases, llm, workshop

HERE = Path(__file__).parent
SHOP = workshop.read(HERE / "shop")
OLD_TESTS = (HERE / "old_tests.py").read_text("utf-8")
HIDDEN_TESTS = (HERE / "hidden_tests.py").read_text("utf-8")  # only for the final check
RULES = """You repair a bug in the Python code of DemoStore. The comments and docstrings describe how the shop must work,
and they are always right. The report comes from a colleague who does not know the code, so it can be wrong about the place.
Repair the reason of the bug and change nothing else. Do not change function names."""
SCHEMA = {
    "type": "object",
    "properties": {"files": {"type": "array", "items": {
        "type": "object",
        "properties": {"name": {"type": "string", "enum": list(SHOP)}, "code": {"type": "string"}},
        "required": ["name", "code"],
        "additionalProperties": False,
    }}},
    "required": ["files"],
    "additionalProperties": False,
}


def broken_shop(case):
    """The code of the shop with the bug of this case."""
    files = dict(SHOP)
    for change in case["changes"]:
        files[change["file"]] = files[change["file"]].replace(change["right"], change["wrong"])
    return files


def question(report, files):
    return f"CODE\n{workshop.show(files)}\n\nREPORT\n{report}"


def fix(report, files, effort="low", log=None):
    """Return the repaired files and the model answers."""
    answer = llm.ask(f"{RULES}\nReturn every changed file completely.", question(report, files), SCHEMA, 8000, effort=effort)
    return {**files, **{file["name"]: file["code"] for file in answer.data["files"]}}, [answer]


def difference(before, after):
    """The changed lines, to show them."""
    import difflib
    lines = [line for name in before for line in difflib.unified_diff(
        before[name].splitlines(), after[name].splitlines(), f"{name}.py", f"{name}.py", lineterm="", n=0)]
    return "\n".join(line for line in lines if not line.startswith(("---", "@@"))) or "nothing changed"


def main(fix):
    parser = argparse.ArgumentParser()
    parser.add_argument("bug", type=int)
    parser.add_argument("--hint", action="store_true", help="the report points to the wrong file")
    args = parser.parse_args()
    case = cases.load(__file__)[args.bug - 1]
    report, files = case["hint" if args.hint else "report"], broken_shop(case)
    print(f"REPORT: {report}\n")
    fixed, _ = fix(report, files, log=print)
    print(difference(files, fixed))
    found = workshop.problems(workshop.run(fixed, [OLD_TESTS, HIDDEN_TESTS])["runs"][0])
    print("\nFinal check:", "bug fixed, all old tests pass" if not found else "NOT FIXED\n" + "\n".join(found))


if __name__ == "__main__":
    main(fix)
