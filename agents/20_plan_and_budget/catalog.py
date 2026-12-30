"""The price list for the event, and the check that both versions must pass."""
import json
from itertools import product
from pathlib import Path

PRICES = json.loads(Path(__file__).with_name("prices.json").read_text("utf-8"))
PARTS = list(PRICES)
RISE = 1.15  # the break: the caterers raise their prices by 15 percent


def options(part, raised=False):
    """All options of one part. raised: the new prices for food."""
    factor = RISE if raised and part == "food" else 1
    return {name: {**option, "fixed": round(option["fixed"] * factor, 2), "per_guest": round(option["per_guest"] * factor, 2)}
            for name, option in PRICES[part].items()}


def cost(part, name, guests, raised=False):
    option = options(part, raised)[name]
    return round(option["fixed"] + option["per_guest"] * guests, 2)


def show(part, raised=False):
    rows = [f"{name}: {o['fixed']:g} euros + {o['per_guest']:g} euros per guest, {o['stars']} stars, {o['note']}"
            + (f", at most {o['seats']} guests" if "seats" in o else "") for name, o in options(part, raised).items()]
    return f"{part.upper()}\n" + "\n".join(rows)


def total(plan, guests, raised=False):
    return round(sum(cost(part, name, guests, raised) for part, name in plan.items()), 2)


def problems(event, plan, raised=False):
    """Return everything that is wrong with a full plan. An empty list means: we can book it."""
    found, guests = [], event["guests"]
    price = total(plan, guests, raised)
    if price > event["budget"]:
        found.append(f"The plan costs {price:.2f} euros. That is {price - event['budget']:.2f} euros too much.")
    stars = sum(PRICES[part][name]["stars"] for part, name in plan.items())
    if stars < event["stars"]:
        found.append(f"The plan has {stars} stars. It needs {event['stars'] - stars} more.")
    seats = PRICES["place"][plan["place"]]["seats"]
    if seats < guests:
        found.append(f"{plan['place']} has only {seats} seats for {guests} guests.")
    for part, tag in event["needs"].items():
        if tag not in PRICES[part][plan[part]]["tags"]:
            found.append(f"The wish for {part} is not fulfilled: {tag}.")
    return found


def solutions(event, raised=False):
    """All possible plans that are fine. Only for the test: is there a solution at all?"""
    plans = (dict(zip(PARTS, names)) for names in product(*PRICES.values()))
    return [plan for plan in plans if not problems(event, plan, raised)]
