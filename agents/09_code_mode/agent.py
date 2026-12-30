"""Agent version: the model writes a short program. It runs in a locked sandbox, and only the result returns."""
import argparse
import json

import records
import sandbox
from kit import cases, llm

TRIES = 2
SYSTEM = f"""You answer questions about the deliveries of DemoStore with a short Python program.
{records.RULE}
The list records already exists, with {len(records.ROWS)} dictionaries. Dates are text like 2026-11-30. Two examples:
{json.dumps(records.ROWS[0])}
{json.dumps(records.ROWS[1])}
Use only the standard library. There is no internet, and no file can be written.
Print only the final answer: a number, a name, or names separated by commas. Money with two decimals."""

SCHEMA = {
    "type": "object",
    "properties": {"program": {"type": "string"}},
    "required": ["program"],
    "additionalProperties": False,
}


def solve(question, log=None):
    """Return the printed answer (or None) and the model answers."""
    answers, text = [], f"QUESTION\n{question}"
    for _ in range(TRIES):
        answer = llm.ask(SYSTEM, text, SCHEMA)
        answers.append(answer)
        program = answer.data["program"]
        if log:
            log(program)
        try:
            return sandbox.run(program, records.ROWS), answers
        except sandbox.SandboxError as error:
            if log:
                log(f"SANDBOX: {error}")
            text += f"\n\nYOUR PROGRAM\n{program}\n\nIT FAILED\n{error}\nWrite it again."
    return None, answers


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", type=int)
    parser.add_argument("--loop", action="store_true", help="run a program that never ends")
    args = parser.parse_args()
    if args.loop:
        program = "while True:\n    pass"
        print(program)
        try:
            print(sandbox.run(program, []))
        except sandbox.SandboxError as error:
            print("SANDBOX:", error)
    else:
        case = cases.load(__file__)[args.question - 1]
        print(case["question"], "\n")
        result, answers = solve(case["question"], print)
        print(f"\nAnswer: {result}  Input tokens: {sum(a.input_tokens for a in answers):,}  "
              f"Cost: ${sum(a.cost for a in answers):.6f}")
