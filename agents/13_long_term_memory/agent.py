"""Agent version: one short, dated memory for each customer. After every chat, the model updates it."""
import argparse
import re

from sklearn.feature_extraction.text import TfidfVectorizer

import simple
from kit import cases, llm

MAX_LINES, MAX_LENGTH = 25, 120
UPDATE = """You keep a short memory about one customer of DemoStore. You get the memory and one new chat.
Return only what must change in the memory. Most chats change nothing, then return an empty list.
Keep what helps us in later chats: address, health, wishes, contact, family, sizes, business.
Do not keep single orders, questions about products, or small talk.
topic: a short name. If the memory already has a topic for this, use exactly the same name.
value: the full new value of the topic, in a few words. If something is added, repeat the old part."""
UPDATE_SCHEMA = {
    "type": "object",
    "properties": {"changes": {"type": "array", "items": {
        "type": "object",
        "properties": {"topic": {"type": "string"}, "value": {"type": "string"}},
        "required": ["topic", "value"],
        "additionalProperties": False,
    }}},
    "required": ["changes"],
    "additionalProperties": False,
}


def show(memory):
    return "\n".join(f"{topic}: {line['value']} (since {line['since']}{line['before']})"
                     for topic, line in memory.items()) or "empty"


def update(memory, day, changes):
    """Code writes the memory, with the date. The old value stays in the line."""
    for change in changes:
        topic, value = change["topic"].strip(), change["value"]
        value = re.sub(r"\s*\(since .*", "", value).strip()[:MAX_LENGTH]  # the model sometimes copies our date
        topic = next((known for known in memory if known.casefold() == topic.casefold()), topic)
        old = memory.get(topic)
        if not topic or not value or old and old["value"] == value or not old and len(memory) >= MAX_LINES:
            continue
        before = f"; before {day}: {old['value']}" if old else ""
        memory[topic] = {"value": value, "since": day, "before": before}
    return memory


def remember(customer, log=None):
    """Read all chats in their order. This happens once for each chat, not for every question."""
    memory, answers = {}, []
    for chat in simple.CHATS[customer]:
        reply = llm.ask(UPDATE, f"MEMORY\n{show(memory)}\n\nCHAT OF {chat['date']}\n{chat['text']}", UPDATE_SCHEMA)
        answers.append(reply)
        update(memory, chat["date"], reply.data["changes"])
        if log and reply.data["changes"]:
            log(chat["date"], "; ".join(f"{c['topic']} = {c['value']}" for c in reply.data["changes"]))
    return memory, answers


def search(customer, question, count=3):
    """The old chats are not deleted. Find the ones that share the most important words with the question."""
    chats = simple.CHATS[customer]
    words = TfidfVectorizer(sublinear_tf=True, stop_words="english")
    points = (words.fit_transform(chat["text"] for chat in chats) @ words.transform([question]).T).toarray().ravel()
    best = sorted(range(len(chats)), key=lambda place: -points[place])[:count]
    return [chats[place] for place in sorted(best) if points[place] > 0]


def solve(customer, question, memory, first=False, log=None):
    """Return the answer and the model answers."""
    reply = llm.ask(simple.SYSTEM, f"MEMORY ABOUT {customer}\n{show(memory)}\n\nQUESTION\n{question}", simple.SCHEMA)
    if reply.data["known"] or first:
        return reply.data, [reply]
    found = search(customer, question)  # the fix: look into the old chats if the memory does not know it
    if log:
        log("Not in the memory. Reading the chats of", ", ".join(chat["date"] for chat in found))
    if not found:
        return reply.data, [reply]
    second = llm.ask(simple.SYSTEM, f"CUSTOMER: {customer}\n\n{simple.text(found)}\n\nQUESTION\n{question}", simple.SCHEMA)
    return second.data, [reply, second]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", type=int)
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    parser.add_argument("--memory", action="store_true", help="show how the memory grows")
    args = parser.parse_args()
    case = cases.load(__file__)[args.question - 1]
    memory, _ = remember(case["customer"], print if args.memory else None)
    print(f"\nMEMORY ABOUT {case['customer']}\n{show(memory)}\n\n{case['question']}")
    data, answers = solve(case["customer"], case["question"], memory, args.first, print)
    print("Answer:", data["answer"] if data["known"] else "I don't know.")
    print(f"Input tokens: {sum(a.input_tokens for a in answers):,}  Cost: ${sum(a.cost for a in answers):.6f}")
