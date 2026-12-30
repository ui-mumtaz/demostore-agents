"""Simple version: put all 200 tool definitions into every request."""
import sys

import tools
from kit import cases, llm

SYSTEM = """You choose the one internal tool of DemoStore that does what the employee asks.
Return its exact name. Return none if no tool in the list fits."""

SCHEMA = {
    "type": "object",
    "properties": {"tool": {"type": "string"}},
    "required": ["tool"],
    "additionalProperties": False,
}


def choose(request, names=tuple(tools.TOOLS), cache=False):
    """Return the name of the tool and the model answers."""
    listed, question = f"TOOLS\n{tools.text(names)}\n\n", f"REQUEST\n{request}"
    if cache:
        answer = llm.ask(SYSTEM, question, SCHEMA, shared=listed)
    else:
        answer = llm.ask(SYSTEM, listed + question, SCHEMA)
    return answer.data["tool"], [answer]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    tool, (answer,) = choose(case["request"])
    print(f"{case['request']}\nTool: {tool}\nInput tokens: {answer.input_tokens}  Cost: ${answer.cost:.6f}")
