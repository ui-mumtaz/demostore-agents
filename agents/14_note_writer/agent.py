"""Agent version: collect facts with quotes first. Then every sentence must point to its facts, and code checks it."""
import argparse
import re

import simple
from kit import cases, llm

FACTS = f"""You prepare a note about a support call for the customer record of DemoStore. Collect the facts for it.
{simple.NEEDS}
fact: one short statement. quote: the words from the call that prove it, copied exactly from one single line."""
FACTS_SCHEMA = {
    "type": "object",
    "properties": {"facts": {"type": "array", "items": {
        "type": "object",
        "properties": {"fact": {"type": "string"}, "quote": {"type": "string"}},
        "required": ["fact", "quote"],
        "additionalProperties": False,
    }}},
    "required": ["facts"],
    "additionalProperties": False,
}
WRITE = """You write a short note about a support call from a list of facts. Use only these facts, and use all of them.
Write short, simple sentences and every number as digits. For each sentence, give the numbers of the facts it uses."""
WRITE_SCHEMA = {
    "type": "object",
    "properties": {"sentences": {"type": "array", "items": {
        "type": "object",
        "properties": {"text": {"type": "string"}, "facts": {"type": "array", "items": {"type": "integer"}}},
        "required": ["text", "facts"],
        "additionalProperties": False,
    }}},
    "required": ["sentences"],
    "additionalProperties": False,
}


def plain(text):
    return " ".join(re.sub(r"[^a-z0-9.]+", " ", text.lower().replace("’", "'")).split()).strip(". ")


WORDS = "one two three four five six seven eight nine ten".split()


def numbers(text):
    """All numbers in a text. 128.00 and 128 are the same number, and so are "one" and 1."""
    text = re.sub(rf"\b({'|'.join(WORDS)})\b", lambda word: str(WORDS.index(word[0].lower()) + 1), text, flags=re.IGNORECASE)
    return {f"{float(number):g}" for number in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))}


def proved(facts, call):
    """Keep a fact only if its quote is really in the call, and all its numbers, too."""
    return {place: fact for place, fact in enumerate(facts, 1)
            if plain(fact["quote"]) and plain(fact["quote"]) in plain(call)
            and numbers(fact["fact"]) <= numbers(call)}


def problem(sentence, facts):
    """Return why this sentence may not stay in the note, or None."""
    used = [facts.get(number) for number in sentence["facts"]]
    if not used or None in used:
        return "no proved fact"
    allowed = numbers(" ".join(f"{fact['fact']} {fact['quote']}" for fact in used))
    wrong = numbers(sentence["text"]) - allowed
    return f"number {', '.join(sorted(wrong))} is not in its facts" if wrong else None


def write(call, tamper=None, log=None):
    """Return the note, the model answers and the removed sentences."""
    first = llm.ask(FACTS, f"CALL\n{call}", FACTS_SCHEMA)
    facts = proved(first.data["facts"], call)
    listed = "\n".join(f"{number}. {fact['fact']}" for number, fact in facts.items())
    second = llm.ask(WRITE, f"FACTS\n{listed}", WRITE_SCHEMA)
    good, removed = [], []
    for sentence in second.data["sentences"]:
        if tamper:
            sentence = {**sentence, "text": sentence["text"].replace(*tamper)}
        reason = problem(sentence, facts)
        (removed if reason else good).append((sentence["text"], reason))
        if log:
            log(f"{'REMOVED' if reason else 'ok':<8}{sentence['text']}  <- facts {sentence['facts']}"
                + (f"  ({reason})" if reason else ""))
    return " ".join(text for text, _ in good), [first, second], removed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("call", type=int)
    parser.add_argument("--tamper", nargs=2, metavar=("OLD", "NEW"), help="change a value in the finished sentences")
    args = parser.parse_args()
    note, _, _ = write(cases.load(__file__)[args.call - 1]["call"], args.tamper, print)
    print(f"\nNOTE\n{note}")
