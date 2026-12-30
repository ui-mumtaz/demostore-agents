"""Simple version: the model writes tests for old code, and we keep all of them."""
import argparse
from pathlib import Path

from kit import llm, workshop

HERE = Path(__file__).parent
NEW = workshop.read(HERE / "new_code")  # written after the first runs, for a second look
OLD = {**workshop.read(HERE / "old_code"), **NEW}
SYSTEM = """You write tests for old Python code that has no tests yet. The docstrings describe how it must work.
Return 10 tests. Every test is a complete small Python file: its imports, and exactly one function test_... with assert.
Test the limits and the special cases. Use only the standard library and the module itself."""
SCHEMA = {
    "type": "object",
    "properties": {"tests": {"type": "array", "items": {"type": "string"}}},
    "required": ["tests"],
    "additionalProperties": False,
}


def write(name):
    """Return the tests and the model answers."""
    answer = llm.ask(SYSTEM, f"=== {name}.py ===\n{OLD[name]}", SCHEMA, 8000)
    return answer.data["tests"], [answer]


def main(write):
    parser = argparse.ArgumentParser()
    parser.add_argument("module", choices=list(OLD))
    parser.add_argument("--empty", action="store_true", help="add a test that checks nothing")
    parser.add_argument("--first", action="store_true", help="the filter before the fix")
    args = parser.parse_args()
    options = {"empty": args.empty, "first": args.first, "log": print} if write is not globals()["write"] else {}
    tests, _ = write(args.module, **options)
    print("\n\n".join(tests) if not options else f"\n{len(tests)} tests stay.")


if __name__ == "__main__":
    main(write)
