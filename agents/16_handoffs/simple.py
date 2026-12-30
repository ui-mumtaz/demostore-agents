"""Simple version: one agent holds the rules of all four teams and sees the whole conversation."""
import argparse

import teams
from kit import cases, llm

RULES = "\n\n".join(f"{name.upper()}\n{text}" for name, text in teams.TEAMS.items())
SYSTEM = f"""You work in the support of DemoStore. Today is {teams.TODAY}. Choose exactly one action for the last message.
The conversation shows what the customer wrote before, and what we did. Earlier wishes are already done.
order: the order number for this action. reply: one or two friendly sentences to the customer.

{RULES}"""
SCHEMA = teams.schema([action for actions in teams.ACTIONS.values() for action in actions])


def talk(history):
    return "\n".join(f"Customer: {message}\nWe did: {action} for {order}" for message, action, order in history) or "nothing yet"


def turn(orders, history, message, effort="low"):
    """Return the action, the order and the model answers."""
    answer = llm.ask(SYSTEM, f"ORDERS\n{teams.show(orders)}\n\nCONVERSATION\n{talk(history)}\n\nLAST MESSAGE\n{message}",
                     SCHEMA, effort=effort)
    return answer.data, [answer]


def conversation(case, turn, **options):
    """Play all messages of one customer. Return one result for every message."""
    history, results = [], []
    for message in case["messages"]:
        data, answers = turn(case["orders"], history, message, **options)
        history.append((message, data["action"], data["order"]))
        results.append((data, answers))
    return results


def main(turn):
    parser = argparse.ArgumentParser()
    parser.add_argument("customer", type=int)
    parser.add_argument("--wrong", action="store_true", help="the first team is always wrong")
    parser.add_argument("--first", action="store_true", help="the version before the fix: no way back")
    args = parser.parse_args()
    case = cases.load(__file__)[args.customer - 1]
    options = {"wrong": args.wrong, "first": args.first, "log": print} if turn is not globals()["turn"] else {}
    print(teams.show(case["orders"]))
    history = []
    for message, right in zip(case["messages"], case["actions"]):
        print(f"\nCustomer: {message}")
        data, _ = turn(case["orders"], history, message, **options)
        history.append((message, data["action"], data["order"]))
        good = [data["action"], data["order"]] == right
        print(f"Action: {data['action']} {data['order']}  {'ok' if good else 'WRONG, right is ' + ' '.join(right)}")
        print(f"Reply: {data['reply']}")


if __name__ == "__main__":
    main(turn)
