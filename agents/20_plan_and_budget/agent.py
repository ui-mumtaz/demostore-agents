"""Agent version: plan all parts first. Code adds up the costs, and nothing is booked before the plan is right."""
import catalog
import simple
from kit import llm

ROUNDS = 5
SYSTEM = """You plan an event for DemoStore. Choose one option for each of the five parts.
The total must stay within the budget, and the stars of all parts together must reach the goal.
Every guest needs a seat, and all wishes must be fulfilled. Our program checks the plan before anything is booked.
If it finds problems, change the plan as little as possible."""
SCHEMA = {
    "type": "object",
    "properties": {part: {"type": "string", "enum": list(options)} for part, options in catalog.PRICES.items()},
    "required": catalog.PARTS,
    "additionalProperties": False,
}


def make_plan(event, raised, start, log):
    """Ask for a plan until code finds no problem. Return the plan or None."""
    answers, tried = [], start
    prices = "\n\n".join(catalog.show(part, raised) for part in catalog.PARTS)
    for number in range(1, ROUNDS + 1):
        plan = llm.ask(SYSTEM, f"{simple.text(event)}\n\n{prices}{tried}", SCHEMA, 8000)
        answers.append(plan)
        found = catalog.problems(event, plan.data, raised)
        log(f"Plan {number}: {', '.join(plan.data.values())}. {catalog.total(plan.data, event['guests'], raised):.2f} euros")
        if not found:
            return plan.data, answers
        log("  " + " ".join(found))
        tried += f"\n\nPLAN {number}: {', '.join(plan.data.values())}\nPROBLEMS: {' '.join(found)}"
    return None, answers


def organize(event, raised=False, first=False, log=lambda *_: None):
    """Return the booked plan (or None) and the model answers. raised: prices rise when the plan is ready."""
    plan, answers = make_plan(event, False, "", log)
    if plan and raised and not first:  # the fix: check the prices again right before booking
        found = catalog.problems(event, plan, True)
        if found:
            log("Before booking, the prices are different. " + " ".join(found))
            start = f"\n\nOLD PLAN: {', '.join(plan.values())}\nPROBLEMS WITH THE NEW PRICES: {' '.join(found)}"
            plan, more = make_plan(event, True, start, log)
            answers += more
    if plan:
        log("Booked: " + ", ".join(plan.values()))
    return plan, answers


if __name__ == "__main__":
    simple.main(organize)
