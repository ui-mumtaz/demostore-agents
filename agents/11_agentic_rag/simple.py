"""Simple version: one search with the question, three pages, one answer."""
import argparse

import handbook
from kit import cases, llm

RULES = """You answer questions about the policies of DemoStore. Use only the handbook pages you get.
Answer in one or two short sentences. Name the pages you used, for example P-01.
If the pages do not contain the answer, set known to false and leave the answer empty. Never use your own knowledge."""

SCHEMA = {
    "type": "object",
    "properties": {
        "known": {"type": "boolean"},
        "answer": {"type": "string"},
        "pages": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["known", "answer", "pages"],
    "additionalProperties": False,
}


# A better simple version: it gets all pages and the list of contents.
CLEAR = RULES + "\nIf a page is in the list of contents but missing below, and it could decide the question, set known to false."


def solve(question, count=3, everything=False, log=None, clear=False):
    """Return the answer (known, answer, pages) and the model answers."""
    if everything:  # no search at all: the whole handbook, kept in the cache of the provider
        contents = f"LIST OF CONTENTS\n{handbook.CONTENTS}\n\n" if clear else ""
        reply = llm.ask(CLEAR if clear else RULES, f"QUESTION\n{question}", SCHEMA,
                        shared=f"{contents}HANDBOOK\n{handbook.text(handbook.PAGES)}\n\n")
        return reply.data, [reply]
    found = handbook.search(question, count)
    if log:
        log("Found:", ", ".join(handbook.PAGES[number].split("\n")[0] for number in found))
    reply = llm.ask(RULES, f"PAGES\n{handbook.text(found)}\n\nQUESTION\n{question}", SCHEMA)
    return reply.data, [reply]


def main(solve):
    parser = argparse.ArgumentParser()
    parser.add_argument("question", help="a number from the test, or your own question")
    parser.add_argument("--remove", help="take pages out of the handbook, for example P-14")
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    question = args.question
    if question.isdigit():
        question = cases.load(__file__)[int(question) - 1]["question"]
    print(question)
    data, answers = solve(question, args)
    print("Answer:", data["answer"] if data["known"] else "I don't know. The handbook does not say it.")
    if data["known"]:
        print("Source:", ", ".join(data["pages"]))
    print(f"Model calls: {len(answers)}  Input tokens: {sum(a.input_tokens for a in answers):,}")


if __name__ == "__main__":
    main(lambda question, args: solve(question, log=print))
