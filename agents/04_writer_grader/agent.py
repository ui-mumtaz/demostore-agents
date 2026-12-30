"""Agent version: check the text, let the writer repair it, check again. At most 3 rounds.

The fix: code checks the 8 rules, because code can count. The model checks only the facts.
"""
import argparse

import simple
from kit import cases, llm

ROUNDS = 3
GRADER = (
    "You check a product text for DemoStore. You did not write it. Check every rule and list only\n"
    "the broken ones, with a short reason. Return an empty list if every rule is met.\nRULES\n"
)
GRADES = {
    "type": "object",
    "properties": {"broken": {"type": "array", "items": {
        "type": "object",
        "properties": {"rule": {"type": "integer"}, "reason": {"type": "string"}},
        "required": ["rule", "reason"],
        "additionalProperties": False,
    }}},
    "required": ["broken"],
    "additionalProperties": False,
}
FACTS = (
    "You check a product text for DemoStore. You did not write it. List only statements that the\n"
    "product sheet does not support. Use rule number 0. The sentence about delivery is always fine.\n"
    "Return an empty list if everything is supported."
)
CONFLICT = {9: "The text has 40 words or fewer."}  # cannot be true together with rule 1


def grade(case, text, rules, first):
    """Return the broken rules with a reason, and the model answers that were needed."""
    question = f"SHEET\n{case['sheet']}\n\nTEXT\n{text}"
    if first:  # the first version: the model checks every rule
        listed = "\n".join(f"{number}. {rule}" for number, rule in rules.items())
        answer = llm.ask(GRADER + listed, question, GRADES)
        return answer.data["broken"], [answer]
    count = len(simple.words(text))
    numbers = simple.broken_rules(text, case["must_have"]) + [9] * (9 in rules and count > 40)
    if numbers:  # no model needed
        return [{"rule": n, "reason": f"{rules[n]} Now it has {count} words." if n in (1, 9) else rules[n]}
                for n in numbers], []
    answer = llm.ask(FACTS, question, GRADES)
    return answer.data["broken"], [answer]


def write(case, rules=simple.RULES, log=None, first=False, system=simple.SYSTEM):
    """Return the text, the model answers and True if the grader found nothing at the end."""
    sheet = case["sheet"]
    if rules != simple.RULES:
        system += "".join(f"\n{number}. {rule}" for number, rule in rules.items() if number > 8)
    text, answers = simple.write(sheet, system)

    for round_number in range(1, ROUNDS + 1):
        broken, more = grade(case, text, rules, first)
        answers += more
        if log:
            log(round_number, text, broken)
        if not broken:
            return text, answers, True
        if round_number == ROUNDS:
            break  # no more repairs: a person must look
        notes = "\n".join(f"- rule {item['rule']}: {item['reason']}" for item in broken)
        repair = f"{sheet}\n\nYOUR LAST TEXT\n{text}\n\nA checker found these problems:\n{notes}\nWrite the text again."
        text, more = simple.write(repair, system)
        answers += more
    return text, answers, False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("product", type=int)
    parser.add_argument("--conflict", action="store_true", help="add a rule that fights with rule 1")
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    case = cases.load(__file__)[args.product - 1]

    def log(number, text, broken):
        print(f"Round {number}: {len(simple.words(text))} words. Check:",
              "; ".join(f"rule {b['rule']}, {b['reason']}" for b in broken) or "all rules met")

    rules = {**simple.RULES, **CONFLICT} if args.conflict else simple.RULES
    text, answers, passed = write(case, rules, log, args.first)
    print(f"\n{text}\n\nModel calls: {len(answers)}, cost ${sum(a.cost for a in answers):.6f}")
    print("Result:", "publish" if passed else f"stopped after {ROUNDS} rounds, a person decides")
