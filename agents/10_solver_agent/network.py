"""The delivery network of DemoStore, and a real solver that finds the cheapest plan."""
import random
import sys

import numpy as np
from scipy.optimize import linprog

CAPACITY = {"North": 520, "East": 410, "South": 460, "West": 350}  # parcels a day
DEMAND = {"Aldon": 180, "Birk": 140, "Corin": 210, "Dorn": 95, "Elmar": 160, "Fenn": 120, "Garth": 175, "Holm": 110}
COST = {  # euros for one parcel, in the order of DEMAND
    "North": [2.10, 3.40, 5.20, 4.10, 6.30, 2.90, 5.80, 4.70],
    "East": [4.60, 2.20, 3.10, 5.50, 2.70, 4.90, 6.10, 3.80],
    "South": [5.90, 4.80, 2.40, 3.30, 4.20, 6.00, 2.30, 5.10],
    "West": [3.70, 5.60, 4.40, 2.00, 5.30, 3.20, 3.60, 2.60],
}
if "--big" in sys.argv:  # 8 warehouses and 20 regions, always the same numbers
    _rng = random.Random(10)
    DEMAND = {f"Area{number}": _rng.randrange(60, 240, 5) for number in range(1, 21)}
    CAPACITY = {f"Hub{number}": _rng.randrange(330, 520, 10) for number in range(1, 9)}
    COST = {name: [_rng.randrange(200, 700, 10) / 100 for _ in DEMAND] for name in CAPACITY}
NOTHING = {"close": [], "capacity": [], "demand": [], "blocked": [], "cost": []}


def text():
    lines = ["CAPACITY (parcels a day): " + ", ".join(f"{name} {size}" for name, size in CAPACITY.items()),
             "DEMAND (parcels a day): " + ", ".join(f"{name} {size}" for name, size in DEMAND.items()),
             "COST OF ONE PARCEL IN EUROS"]
    return "\n".join(lines + [f"from {name}: " + ", ".join(f"{region} {cost:.2f}" for region, cost in zip(DEMAND, row))
                              for name, row in COST.items()])


def apply(change):
    """Put one change into the numbers. Unknown names raise a KeyError."""
    capacity, demand = dict(CAPACITY), dict(DEMAND)
    cost = {name: dict(zip(DEMAND, row)) for name, row in COST.items()}
    for item in change["capacity"]:
        capacity[item["warehouse"]] = item["parcels"]
    for name in change["close"]:
        capacity[name] = 0 * capacity[name]  # a wrong name stops here
    for item in change["demand"]:
        demand[item["region"]] = round(demand[item["region"]] * (1 + item["percent"] / 100))
    for item in change["cost"]:
        for region in demand:
            cost[item["warehouse"]][region] *= 1 + item["percent"] / 100
    blocked = {(item["warehouse"], item["region"]) for item in change["blocked"]}
    for name, region in blocked:
        cost[name][region]  # a wrong name stops here
    return capacity, demand, cost, blocked


def solve(change=NOTHING):
    """Return the cheapest plan {(warehouse, region): parcels} and its cost, or (None, None)."""
    capacity, demand, cost, blocked = apply(change)
    ways = [(name, region) for name in capacity for region in demand]
    result = linprog(
        [cost[name][region] for name, region in ways],
        A_ub=np.array([[way[0] == name for way in ways] for name in capacity], float), b_ub=list(capacity.values()),
        A_eq=np.array([[way[1] == region for way in ways] for region in demand], float), b_eq=list(demand.values()),
        bounds=[(0, 0 if way in blocked else None) for way in ways], method="highs")
    if result.status == 2:  # the solver has proved that no plan exists
        return None, None
    if not result.success:
        raise RuntimeError(result.message)
    return {way: round(size, 3) for way, size in zip(ways, result.x) if size > 0.0005}, round(result.fun, 2)


def problems(plan, change):
    """Check any plan against the changed numbers."""
    capacity, demand, _, blocked = apply(change)
    found = [f"{name} sends too much" for name in capacity
             if sum(size for (start, _), size in plan.items() if start == name) > capacity[name] + 0.01]
    found += [f"{region} gets the wrong number" for region in demand
              if abs(sum(size for (_, end), size in plan.items() if end == region) - demand[region]) > 0.01]
    return found + [f"{way} is blocked" for way in blocked if plan.get(way, 0) > 0.01]


def price(plan, change):
    cost = apply(change)[2]
    return round(sum(size * cost[name][region] for (name, region), size in plan.items()), 2)
