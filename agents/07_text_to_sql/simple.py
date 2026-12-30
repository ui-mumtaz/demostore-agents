"""Simple version: one prompt writes the query, and the result is the answer."""
import sqlite3
import sys

import shop
from kit import cases, llm

SYSTEM = f"""You write one SQLite query that answers a question about DemoStore.
Return only the columns that the question asks for, and no others.
Sales are quantity times the price in the order lines, without shipping. Return money in euros.
Today is 30 November 2026.

{shop.SCHEMA}"""

# The same prompt with a list of the stored codes. Written by a person, once.
CLEAR = SYSTEM + """

STORED VALUES
customers.region: N = north, S = south, E = east, W = west
customers.type: PRV = private, BUS = business
products.category: KIT = kitchen, LIV = living room, OUT = outdoor, TEC = electronics
orders.status: NEW = not sent yet, SHP = on its way, DLV = delivered, CXL = cancelled, RTN = returned
orders.payment: CC = card, INV = invoice, WAL = digital wallet
dates are text like 2026-03-31"""

SCHEMA = {
    "type": "object",
    "properties": {"sql": {"type": "string"}},
    "required": ["sql"],
    "additionalProperties": False,
}


def solve(question, system=SYSTEM):
    """Return the rows (or None), the model answers and the query."""
    answer = llm.ask(system, question, SCHEMA)
    try:
        return shop.run(answer.data["sql"]), [answer], answer.data["sql"]
    except (sqlite3.Error, sqlite3.Warning):
        return None, [answer], answer.data["sql"]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    rows, _, sql = solve(case["question"])
    print(case["question"], "\n\n" + sql, "\n\nAnswer:", rows)
