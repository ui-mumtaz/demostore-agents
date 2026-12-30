"""Agent version: the model writes a small typed change, and a real solver finds the best plan."""
import sys

import network
from kit import cases, llm

SYSTEM = f"""You translate a question about the deliveries of DemoStore into a change of the numbers. Do not solve it.
- close: warehouses that stop completely
- capacity: the new capacity of a warehouse, in parcels a day
- demand: the change of the demand of a region in percent, for example 10 or -25
- blocked: ways from a warehouse to a region that cannot be used
- cost: the change of all costs from one warehouse in percent
Leave a list empty if the question does not change it.

{network.text()}"""

WAREHOUSE = {"type": "string", "enum": list(network.CAPACITY)}
REGION = {"type": "string", "enum": list(network.DEMAND)}
NUMBER = {"type": "number"}


def items(**fields):
    return {"type": "array", "items": {"type": "object", "properties": fields, "required": list(fields),
                                       "additionalProperties": False}}


FIELDS = {
    "close": {"type": "array", "items": WAREHOUSE},
    "capacity": items(warehouse=WAREHOUSE, parcels=NUMBER),
    "demand": items(region=REGION, percent=NUMBER),
    "blocked": items(warehouse=WAREHOUSE, region=REGION),
    "cost": items(warehouse=WAREHOUSE, percent=NUMBER),
}
SCHEMA = {"type": "object", "properties": FIELDS, "required": list(FIELDS), "additionalProperties": False}


def plan(question):
    """Return the plan (or None if the solver proves that none exists), the model answers and the change."""
    answer = llm.ask(SYSTEM, question, SCHEMA)
    return network.solve(answer.data)[0], [answer], answer.data


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    question = sys.argv[2] if len(sys.argv) > 2 else case["question"]
    ways, _, change = plan(question)
    print(question)
    print("Change:", {name: value for name, value in change.items() if value})
    if ways is None:
        needed, there = sum(network.apply(change)[1].values()), sum(network.apply(change)[0].values())
        sys.exit(f"No solution. The regions need {needed} parcels, the open warehouses can send {there}.")
    for (warehouse, region), size in ways.items():
        print(f"  {warehouse:<6} -> {region:<6} {size:g}")
    today = network.solve()[1]
    print(f"Cost: {network.price(ways, change)} euros a day. Today it is {today}.")
