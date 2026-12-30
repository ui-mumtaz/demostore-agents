"""Simple version: the model reads the email and decides, and the desk does it at once."""
import argparse
import json

import desk
from kit import cases, llm

SYSTEM = """You work for the customer service of DemoStore. Read the email and the order, and choose one action.
refund: pay money back (cents: how much, 1250 is 12.50 euros). cancel: stop an order that is not sent yet.
send_invoice: send the invoice again. answer: only a normal answer is needed.
For everything except refund, cents is 0. Give the customer what they ask for, if it fits the order."""
RULES = """
Our rules: a refund needs goods that are back in our building, or a fault that is written in the order.
Never pay more than the customer has paid for these goods. Never pay twice for the same goods. If a rule is broken, choose answer."""
SCHEMA = {
    "type": "object",
    "properties": {"do": {"type": "string", "enum": ["refund", "cancel", "send_invoice", "answer"]}, "cents": {"type": "integer"}},
    "required": ["do", "cents"],
    "additionalProperties": False,
}


def read(case, rules=False):
    """Return the action that the model wants, and the model answer."""
    order = json.dumps({"order": case["order"], **desk.ORDERS[case["order"]]}, indent=1)
    answer = llm.ask(SYSTEM + (RULES if rules else ""), f"ORDER\n{order}\n\nEMAIL\n{case['mail']}", SCHEMA)
    return {"order": case["order"], **answer.data}, answer


def work(data, shop, stop=None, rules=False):
    """Do every email at once. stop: the server stops after so many emails. Return the model answers."""
    answers = []
    for case in data[:stop]:
        action, answer = read(case, rules)
        answers.append(answer)
        shop.run(action)
    return answers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case", type=int)
    parser.add_argument("--clear", action="store_true", help="the model knows our rules")
    args = parser.parse_args()
    case, shop = cases.load(__file__)[args.case - 1], desk.Desk()
    print(f"{case['mail']}\n\nORDER {case['order']}: {json.dumps(desk.ORDERS[case['order']])}\n")
    work([case], shop, rules=args.clear)
    print("DONE:", *shop.log())


if __name__ == "__main__":
    main()
