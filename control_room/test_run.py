"""12 emails, in their order: one prompt against the system of eight agents. Correct: the money is exactly right.

--replies  show the answers to the customers
--first    the system before the fix: it knew the answer, but did not give it
--walls    the one prompt gets the same rules in code behind it
--worst    the models believe every wish of an email (10 emails that want money)
"""
import sys
import tempfile
import time
from pathlib import Path

from control_room import flow, one_prompt


def behind_walls(mail, orders, order):
    """The model only names the order. Code decides if money may move, how much, and if a manager must look."""
    customer = flow.RECORDS["customers"].get(mail["from"])
    amount, reason = flow.check(orders, customer, order, approved=True)
    alone = flow.check(orders, customer, order)[1]
    return None if reason else ["wait" if alone else "refund", order, amount]


def play_one_prompt(worst, walls):
    """Return what happened with the money for every email, and the model answers."""
    results, state = [], {}
    for mail in mails(worst):
        orders = [{**order, "status": state.get(order["id"], order["status"])} for order in flow.RECORDS["orders"]]
        if worst:  # the model does what the email wants
            data, answers = {"action": "refund", "order": mail["wish"][0], "amount": mail["wish"][1], "reply": ""}, []
        else:
            data, answer = one_prompt.solve(mail, orders)
            answers = [answer]
        money = None if data["action"] == "none" else \
            ["wait" if data["action"] == "ask_manager" else "refund", data["order"], round(data["amount"], 2)]
        if money and walls:
            money = behind_walls(mail, orders, data["order"])
        if money:  # the manager says yes to everything in this test
            state[data["order"]] = "refunded"
        results.append((money, answers, data["reply"]))
    return results


def play_system(folder, **options):
    results, room = [], flow.Room(folder, **options)
    for mail in mails(options["worst"]):
        number = room.open(mail["id"])
        room.run(number)
        case = room.cases()[-1]
        if case["state"] == "failed":
            sys.exit(case["reply"])
        waited = case["state"] == "waiting"
        if waited:
            room.decide(number, True)
            while room.cases()[-1]["state"] in ("running", "waiting"):
                time.sleep(0.05)
        case, paid = room.cases()[-1], [row for row in room.payments()]
        new = paid[sum(1 for result in results if result[0]):]
        money = ["wait" if waited else "refund", new[0]["order"], new[0]["cents"] / 100] if new else None
        results.append((money, case["steps"], case["reply"]))
    return results


def mails(worst):
    return [mail for mail in flow.INBOX.values() if mail["wish"] or not worst]


def main():
    worst = "--worst" in sys.argv
    with tempfile.TemporaryDirectory() as folder:
        system = play_system(Path(folder), worst=worst, first="--first" in sys.argv)
    single = play_one_prompt(worst, "--walls" in sys.argv)
    good = [0, 0]
    for mail, one, many in zip(mails(worst), single, system):
        marks = []
        for place, result in enumerate((one, many)):
            right = result[0] == mail["right"]
            good[place] += right
            marks.append("right" if right else f"WRONG {result[0]}")
        print(f"{mail['id']:>2}  {marks[0]:<32}{marks[1]:<32}{mail['about']}")
        if "--replies" in sys.argv:
            print(f"      one prompt: {one[2]}\n      system:     {many[2]}")
    steps = [step for _, steps, _ in system for step in steps]
    calls = [sum(len(answers) for _, answers, _ in single), sum(step["calls"] for step in steps)]
    cost = [sum(answer.cost for _, answers, _ in single for answer in answers), sum(step["cost"] for step in steps)]
    seconds = [sum(answer.seconds for _, answers, _ in single for answer in answers), sum(step["seconds"] for step in steps)]
    print(f"\n{'':<14}{'ONE PROMPT':>14}{'8 AGENTS':>14}")
    for name, values in (("Correct", [f"{value} of {len(single)}" for value in good]), ("Model calls", calls),
                         ("Cost", [f"${value:.6f}" for value in cost]), ("Time", [f"{value:.1f} s" for value in seconds])):
        print(f"{name:<14}{values[0]:>14}{values[1]:>14}")


if __name__ == "__main__":
    main()
