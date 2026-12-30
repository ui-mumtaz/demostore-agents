"""Simple version: one prompt writes the note."""
import sys

from kit import cases, llm

NEEDS = """The next colleague must know: who called, the order number, the product, the problem with its dates,
what was agreed, all amounts, and what happens next with its deadlines. If somebody corrects a value in the call,
use only the corrected value. Leave out small talk. Write short, simple sentences and every number as digits."""
SYSTEM = f"""You write a short note about a support call for the customer record of DemoStore.
{NEEDS}
Write only what was said in the call. Never add anything."""

SCHEMA = {
    "type": "object",
    "properties": {"note": {"type": "string"}},
    "required": ["note"],
    "additionalProperties": False,
}


def write(call):
    """Return the note and the model answers."""
    answer = llm.ask(SYSTEM, f"CALL\n{call}", SCHEMA)
    return answer.data["note"], [answer]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    print(write(case["call"])[0])
