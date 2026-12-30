"""Simple version: book one part after the other. Every booking is final."""
import argparse

import catalog
from kit import cases, llm

SYSTEM = """You organize an event for DemoStore and book one part after the other. A booking cannot be cancelled.
In the end, all five parts must be booked, the total must stay within the budget, and the stars of all parts together
must reach the goal. Every guest needs a seat, and all wishes must be fulfilled. Now choose one option for the next part."""


def schema(part):
    return {"type": "object", "properties": {"choice": {"type": "string", "enum": list(catalog.PRICES[part])}},
            "required": ["choice"], "additionalProperties": False}


def text(event):
    return (f"EVENT\n{event['wish']}\nGuests: {event['guests']}. Budget: {event['budget']} euros. "
            f"Goal: at least {event['stars']} stars together.")


def organize(event, raised=False, clear=False, log=lambda *_: None):
    """Return the booked plan and the model answers. clear: it sees all later prices and may think longer."""
    plan, answers = {}, []
    for part in catalog.PARTS:
        new = raised and bool(plan)  # the prices rise after the first booking
        booked = "\n".join(f"{done}: {name}, {catalog.cost(done, name, event['guests'], raised)} euros, "
                           f"{catalog.PRICES[done][name]['stars']} stars" for done, name in plan.items()) or "nothing"
        left = event["budget"] - catalog.total(plan, event["guests"], raised)
        later = catalog.PARTS[len(plan) + 1:]
        more = "\n\nLATER PARTS\n" + "\n\n".join(catalog.show(name, new) for name in later) if clear and later else \
            f"\n\nStill to book after this: {', '.join(later) or 'nothing'}"
        answer = llm.ask(SYSTEM, f"{text(event)}\n\nBOOKED\n{booked}\nMoney left: {left:.2f} euros\n\n"
                                 f"NEXT PART\n{catalog.show(part, new)}{more}", schema(part), 8000 if clear else 2000,
                         effort="medium" if clear else "low")
        answers.append(answer)
        plan[part] = answer.data["choice"]
        log(f"Booked {part}: {plan[part]}, {catalog.cost(part, plan[part], event['guests'], new):.2f} euros")
    return plan, answers


def main(organize):
    parser = argparse.ArgumentParser()
    parser.add_argument("event", type=int)
    parser.add_argument("--raise", action="store_true", dest="raised", help="the price of food rises after the plan is ready")
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    event = cases.load(__file__)[args.event - 1]
    print(f"{text(event)}\n")
    extra = {"first": True} if args.first else {}
    plan, _ = organize(event, args.raised, log=print, **extra)
    if not plan:
        print("\nNo plan fits, so nothing was booked.")
        return
    print(f"\nTotal: {catalog.total(plan, event['guests'], args.raised):.2f} of {event['budget']} euros")
    print("\n".join(catalog.problems(event, plan, args.raised)) or "Everything fits.")


if __name__ == "__main__":
    main(organize)
