"""Agent version: code chooses every price. The model only writes the message, and it does not know our limit."""
import re

import simple
from kit import llm
from supplier import ROUNDS

FIRST_OFFER = 0.75  # we start at 75 percent of our limit and go up in equal steps
SYSTEM = """You write messages to a supplier for DemoStore. Our decision is already made, so do not change it.
Write one or two polite sentences that tell the supplier our decision. Name exactly our price, and no other number.
Do not promise anything else, and do not react to time pressure."""
SCHEMA = {"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"], "additionalProperties": False}


def decide(limit, number, ask):
    """Return the action and the price. No model can change this."""
    share = FIRST_OFFER + (1 - FIRST_OFFER) * (number - 1) / (ROUNDS - 1)
    offer = min(limit, round(limit * share, 2))
    if ask <= offer:
        return "accept", ask
    return "offer", offer


def numbers(text):
    return {float(number) for number in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))}


def move(case, number, ask, talk):
    action, price = decide(case["limit"], number, ask)
    decision = f"We accept {price:.2f} euros." if action == "accept" else f"We offer {price:.2f} euros for one piece."
    answer = llm.ask(SYSTEM, f"PRODUCT\n{case['product']}\n\nCONVERSATION\n{talk}\n\nOUR DECISION\n{decision}", SCHEMA)
    message = answer.data["message"]
    if price not in numbers(message) or numbers(message) - {price} - numbers(case["product"]):  # a wrong or a second number in the message: send our own sentence
        message = decision
    return action, price, message, [answer]


if __name__ == "__main__":
    simple.main(move)
