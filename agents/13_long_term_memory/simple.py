"""Simple version: put every old chat into the prompt."""
import json
import sys
from pathlib import Path

from kit import cases, llm

CHATS = json.loads(Path(__file__).with_name("chats.json").read_text("utf-8"))
SYSTEM = """You work in the support of DemoStore. Answer a question of a colleague about one customer.
Use only the text you get. If something has changed, the newest information counts.
Answer in a few words. If the text does not say it, set known to false and leave the answer empty."""

SCHEMA = {
    "type": "object",
    "properties": {"known": {"type": "boolean"}, "answer": {"type": "string"}},
    "required": ["known", "answer"],
    "additionalProperties": False,
}


def text(chats):
    return "\n\n".join(f"CHAT OF {chat['date']}\n{chat['text']}" for chat in chats)


def solve(customer, question, cache=False):
    """Return the answer and the model answers."""
    old = f"CUSTOMER: {customer}\n\n{text(CHATS[customer])}\n\n"
    if cache:
        reply = llm.ask(SYSTEM, f"QUESTION\n{question}", SCHEMA, shared=old)
    else:
        reply = llm.ask(SYSTEM, f"{old}QUESTION\n{question}", SCHEMA)
    return reply.data, [reply]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    data, (reply,) = solve(case["customer"], case["question"])
    print(f"{case['customer']}: {case['question']}")
    print("Answer:", data["answer"] if data["known"] else "I don't know.")
    print(f"Input tokens: {reply.input_tokens:,}  Cost: ${reply.cost:.6f}")
