"""Simple version: send all 600 records to the model."""
import sys

import records
from kit import cases, llm

SYSTEM = f"""You answer questions about the deliveries of DemoStore.
{records.RULE}
Return only the final answer as short text: a number, a name, or names separated by commas. Money with two decimals."""

SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}


def solve(question, cache=False, effort="low"):
    """Return the answer and the model answers."""
    data, question = f"RECORDS\n{records.TEXT}\n\n", f"QUESTION\n{question}"
    limit = 8_000 if effort == "low" else 16_000
    if cache:
        answer = llm.ask(SYSTEM, question, SCHEMA, limit, shared=data, effort=effort, unfinished_ok=True)
    else:
        answer = llm.ask(SYSTEM, data + question, SCHEMA, limit, effort=effort, unfinished_ok=True)
    if answer.data is None:
        return "no answer", [answer]
    return answer.data["answer"], [answer]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    result, (answer,) = solve(case["question"])
    print(f"{case['question']}\nAnswer: {result}  Input tokens: {answer.input_tokens:,}  Cost: ${answer.cost:.6f}")
