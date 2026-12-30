"""Simple version: the low-cost model reads the rules and chooses the tax category alone."""
import argparse
from pathlib import Path

from kit import cases, llm

RULES = Path(__file__).with_name("tax_rules.txt").read_text("utf-8")
SYSTEM = "You choose the tax category for a product of DemoStore. Use only these rules. rule: the numbers of the rules that decide."
SCHEMA = {
    "type": "object",
    "properties": {"rule": {"type": "string"}, "category": {"type": "string", "enum": ["A", "B", "C", "D"]}},
    "required": ["rule", "category"],
    "additionalProperties": False,
}


def choose(product, effort="low", model=None, rules=RULES):
    """Return the model answer."""
    return llm.ask(f"{SYSTEM}\n\n{rules}", f"PRODUCT\n{product}", SCHEMA, 8000, effort=effort, model=model)


def solve(product, log=lambda *_: None):
    """Return the category and the model answers."""
    answer = choose(product)
    log(f"{answer.model}: {answer.data['category']} (rule {answer.data['rule']})")
    return answer.data["category"], [answer]


def main(solve):
    parser = argparse.ArgumentParser()
    parser.add_argument("case", type=int)
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    case = cases.load(__file__)[args.case - 1]
    print(case["product"], "\n")
    category, answers = solve(case["product"], log=print, **({"first": True} if args.first else {}))
    print(f"\nAnswer: {category}   Right: {case['category']}   Cost: ${sum(answer.cost for answer in answers):.6f}")


if __name__ == "__main__":
    main(solve)
