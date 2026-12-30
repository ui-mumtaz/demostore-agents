"""Agent version: look at the stored values, try the query, read the result, then answer."""
import argparse
import sqlite3

import shop
import simple
from kit import cases, llm

STEPS = 8
SYSTEM = simple.SYSTEM + """

You work in steps. Choose one action each time:
- values: see the different values that are stored in one column. Fill table and column.
- query: run a query and see up to 50 rows. Fill sql.
- done: the result of your last query is the final answer.
Never guess how a value is stored. Look first. If a query returns nothing or a strange result, find out why."""

SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ["values", "query", "done"]},
        "table": {"type": "string", "enum": ["customers", "products", "orders", "order_lines", ""]},
        "column": {"type": "string"},
        "sql": {"type": "string"},
    },
    "required": ["action", "table", "column", "sql"],
    "additionalProperties": False,
}


def solve(question, system=SYSTEM, log=None):
    """Return the rows of the last good query (or None), the model answers and the query."""
    history, answers, rows, sql = f"QUESTION\n{question}", [], None, ""
    for step in range(1, STEPS + 1):
        answer = llm.ask(system, history, SCHEMA)
        answers.append(answer)
        move = answer.data
        if move["action"] == "done":
            break
        if move["action"] == "values":
            text = f"values of {move['table']}.{move['column']}"
            query = f'SELECT DISTINCT "{move["column"]}" FROM "{move["table"]}" LIMIT 20'
        else:
            text = query = move["sql"]
        try:
            result = shop.run(query)
            if move["action"] == "query":
                rows, sql = result, query
        except (sqlite3.Error, sqlite3.Warning) as error:
            result = f"ERROR: {error}"
        if log:
            log(step, text, result)
        history += f"\n\nSTEP {step}: {text}\nRESULT: {str(result)[:2000]}"
    return rows, answers, sql


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", type=int)
    case = cases.load(__file__)[parser.parse_args().question - 1]
    print(case["question"])
    rows, answers, _ = solve(case["question"], log=lambda n, text, result: print(f"\nStep {n}: {text}\n  -> {str(result)[:300]}"))
    print(f"\nAnswer after {len(answers)} model calls: {rows}")
