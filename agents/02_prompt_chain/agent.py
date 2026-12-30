"""Agent version: read, check the numbers in code, read once more if needed, then save or ask a person."""
import re
import sys
from decimal import Decimal

import simple
from kit import cases, llm


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"))


def gate(record, invoice, first=False):
    """Check the record in code. Return a list of problems, empty if everything is right."""
    problems = []
    for line in record["lines"]:
        if money(Decimal(str(line["quantity"])) * Decimal(str(line["unit_price"]))) != money(line["amount"]):
            problems.append(f"{line['item']}: {line['quantity']} x {line['unit_price']} is not {line['amount']}")

    lines = sum((money(line["amount"]) for line in record["lines"]), Decimal(0))
    if lines != money(record["subtotal"]):
        problems.append(f"the lines add up to {lines}, the subtotal says {money(record['subtotal'])}")

    discount = money(record["discount"])
    if not first:
        discount = abs(discount)  # the fix: a discount can be printed as 99.90 or as -99.90
    total = money(record["subtotal"]) - discount + money(record["shipping"]) + money(record["tax"])
    if total != money(record["total"]):
        problems.append(f"the parts add up to {total}, the total says {money(record['total'])}")

    # The model must not invent a number to make the sums fit.
    printed = {re.sub(r"\D", "", number) for number in re.findall(r"\d[\d.,]*", invoice)}
    for number in [record["total"], *(line["amount"] for line in record["lines"])]:
        if re.sub(r"\D", "", f"{money(number)}") not in printed:
            problems.append(f"{money(number)} is not printed on the invoice")
    return problems


def process(invoice, first=False, system=simple.SYSTEM, once=False):
    """first=True is the version before the fix. once=True never reads a second time."""
    one = llm.ask(system, invoice, simple.SCHEMA, simple.LONG)
    problems = gate(one.data, invoice, first)
    if not problems:
        return "save", one.data, [one]
    if once:
        return "person", one.data, [one]

    note = "\n\nA first reading failed these checks:\n- " + "\n- ".join(problems)
    note += "\nRead the invoice again. If a number is really printed like this, keep it."
    two = llm.ask(system, invoice + note, simple.SCHEMA, simple.LONG)
    result = "person" if gate(two.data, invoice, first) else "save"
    return result, two.data, [one, two]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    result, record, answers = process(case["invoice"])
    print(case["invoice"], f"\nTotal read: {record['total']}  Readings: {len(answers)}")
    for problem in gate(record, case["invoice"]):
        print("Problem:", problem)
    print("Result:", result)
