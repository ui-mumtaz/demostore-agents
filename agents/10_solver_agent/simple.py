"""Simple version: ask the model for the best delivery plan."""
import sys

import network
from kit import cases, llm

SYSTEM = f"""You plan the daily deliveries of DemoStore. Apply the change from the question to the numbers below.
Then find the cheapest plan: every region gets exactly its demand, and no warehouse sends more than its capacity.
Return every way that is used, with its parcels. If no plan can do this, set possible to false and return no ways.
Round a changed demand to whole parcels.

{network.text()}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "possible": {"type": "boolean"},
        "ways": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "warehouse": {"type": "string", "enum": list(network.CAPACITY)},
                "region": {"type": "string", "enum": list(network.DEMAND)},
                "parcels": {"type": "number"},
            },
            "required": ["warehouse", "region", "parcels"],
            "additionalProperties": False,
        }},
    },
    "required": ["possible", "ways"],
    "additionalProperties": False,
}


def plan(question, effort="low"):
    """Return the plan (or None if the model says that none exists) and the model answers."""
    answer = llm.ask(SYSTEM, question, SCHEMA, 16_000, effort=effort, unfinished_ok=True)
    if answer.data is None:
        return "unfinished", [answer]
    if not answer.data["possible"]:
        return None, [answer]
    ways = {}
    for item in answer.data["ways"]:
        way = (item["warehouse"], item["region"])
        ways[way] = ways.get(way, 0) + item["parcels"]
    return ways, [answer]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    ways, _ = plan(case["question"])
    print(case["question"])
    if ways == "unfinished":
        sys.exit("The model used all its tokens and did not finish.")
    if ways is None:
        sys.exit("The model says: no plan is possible.")
    for (warehouse, region), size in ways.items():
        print(f"  {warehouse:<6} -> {region:<6} {size:g}")
    print("Problems:", network.problems(ways, case["change"]) or "none")
    print(f"Cost: {network.price(ways, case['change'])} euros. The cheapest possible: {network.solve(case['change'])[1]}")
