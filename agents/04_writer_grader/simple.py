"""Simple version: write the product text once and publish it."""
import re
import sys

from kit import cases, llm

RULES = {
    1: "The text has 60 to 70 words.",
    2: "The text has exactly 4 sentences.",
    3: "The first sentence has 10 words or fewer.",
    4: "The price and the size from the product sheet are in the text.",
    5: "None of these words: perfect, best, amazing, great, quality, ideal, easy.",
    6: "No question marks and no exclamation marks.",
    7: "The word \"you\" or \"your\" is in the text at least twice.",
    8: "The last sentence is exactly: Delivery takes 2 to 4 days.",
}

SYSTEM = (
    "You write product texts for DemoStore, an online store. Use only facts from the product sheet.\n"
    "Every text follows these rules:\n" + "\n".join(f"{number}. {rule}" for number, rule in RULES.items())
)
CLEAR = SYSTEM + "\nAim for 65 words, and count the words and the sentences before you answer."

SCHEMA = {
    "type": "object",
    "properties": {"text": {"type": "string"}},
    "required": ["text"],
    "additionalProperties": False,
}


def write(sheet, system=SYSTEM):
    answer = llm.ask(system, sheet, SCHEMA)
    return answer.data["text"], [answer]


def words(text):
    return re.findall(r"\S*\w\S*", text)


def broken_rules(text, must_have):
    """Count in code which rules the text breaks."""
    sentences = [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]
    small = text.lower()
    checks = {
        1: 60 <= len(words(text)) <= 70,
        2: len(sentences) == 4,
        3: len(sentences[0].split()) <= 10,
        4: all(fact.lower() in small for fact in must_have),
        5: not re.search(r"\b(perfect|best|amazing|great|quality|ideal|easy)\b", small),
        6: "?" not in text and "!" not in text,
        7: len(re.findall(r"\b(you|your)\b", small)) >= 2,
        8: sentences[-1] == "Delivery takes 2 to 4 days.",
    }
    return [number for number, fine in checks.items() if not fine]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    text, _ = write(case["sheet"])
    print(f"{text}\n\nBroken rules: {broken_rules(text, case['must_have']) or 'none'}")
