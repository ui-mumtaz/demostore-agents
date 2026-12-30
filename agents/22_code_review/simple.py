"""Simple version: one reviewer reads the change and names the bugs."""
import argparse
from pathlib import Path

from kit import cases, llm, workshop

SHOP = workshop.read(Path(__file__).parent.parent / "21_bug_fixer/shop")
RULES = """You review a change in the Python code of DemoStore. The docstrings and comments of the new code describe
how the shop must work. The text of the author says what the change is for.
Report only real bugs that this change brings in: a case where the new code gives a wrong result or crashes.
Do not report style, names, missing tests, or problems that were there before. An empty list is a good answer."""
SCHEMA = {
    "type": "object",
    "properties": {"claims": {"type": "array", "items": {
        "type": "object",
        "properties": {"function": {"type": "string"}, "problem": {"type": "string"}},
        "required": ["function", "problem"],
        "additionalProperties": False,
    }}},
    "required": ["claims"],
    "additionalProperties": False,
}


def versions(case):
    """The code before and after the change."""
    new = dict(SHOP)
    for change in case["changes"]:
        assert new[change["file"]].count(change["old"]) == 1
        new[change["file"]] = new[change["file"]].replace(change["old"], change["new"])
    return SHOP, new


def difference(old, new):
    import difflib
    return "\n".join(line for name in old if old[name] != new[name] for line in difflib.unified_diff(
        old[name].splitlines(), new[name].splitlines(), f"old/{name}.py", f"new/{name}.py", lineterm=""))


def question(case):
    old, new = versions(case)
    return f"NEW CODE\n{workshop.show(new)}\n\nTHE AUTHOR SAYS\n{case['title']}\n\nCHANGE\n{difference(old, new)}"


def review(case, effort="low", log=None):
    """Return the claims and the model answers."""
    answer = llm.ask(RULES, question(case), SCHEMA, 8000, effort=effort)
    return answer.data["claims"], [answer]


def main(review):
    parser = argparse.ArgumentParser()
    parser.add_argument("change", type=int)
    args = parser.parse_args()
    case = cases.load(__file__)[args.change - 1]
    print(f"{case['title']}\n{difference(*versions(case))}\n")
    claims, _ = review(case, log=print)
    print("\nREPORTED BUGS")
    print("\n".join(f"- {claim['function']}: {claim['problem']}" for claim in claims) or "none")
    print("\nTHE REAL BUG:", case["bug"] or "none, this change is clean")


if __name__ == "__main__":
    main(review)
