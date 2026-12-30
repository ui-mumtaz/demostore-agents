"""Agent version: choose pages, read, check the evidence, look once more if needed, then answer or decline."""
import re

import handbook
import simple
from kit import llm

ROUNDS = 2  # one plan, and at most one more search
PLAN = """You search the policy handbook of DemoStore. The search only compares words, so use the words that a
handbook would use, and not the words of the customer. Write 1 to 3 short searches for this question.
If the question needs two rules, write one search for each rule.
{seen}"""
PLAN_SCHEMA = {
    "type": "object",
    "properties": {"searches": {"type": "array", "items": {"type": "string"}}},
    "required": ["searches"],
    "additionalProperties": False,
}
FIRST = simple.RULES + """
First check if the pages are enough: is there a sentence that decides exactly this question?
Look for exceptions and special cases, too. If a rule is missing, set known to false."""
# The first check was too strict. It said no when a rule only had to be applied to a date or a sum.
READ = simple.RULES + """
Apply the rules of the pages to the case in the question, also to its dates, days and sums.
Look for exceptions and special cases, too. Set known to false only if no page has a rule for the question."""


PICK = f"""An employee asks a question about the policies of DemoStore. Here is the list of contents of the handbook.
Return the numbers of all pages that could decide the question, also pages with exceptions. At most 4, the best first.

{handbook.CONTENTS}"""
PICK_SCHEMA = {
    "type": "object",
    "properties": {"pages": {"type": "array", "items": {"type": "string"}}},
    "required": ["pages"],
    "additionalProperties": False,
}
NOTHING = {"known": False, "answer": "", "pages": []}


def solve(question, first=False, log=print):
    """Return the answer (known, answer, pages) and the model answers."""
    if first:
        return solve_first(question, log)
    answers, seen = [], []
    for _ in range(ROUNDS):
        more = f"\n\nThese pages did not have the answer, so choose others: {', '.join(seen)}" if seen else ""
        pick = llm.ask(PICK, question + more, PICK_SCHEMA)
        answers.append(pick)
        # The model sometimes adds the title, so take only the number.
        numbers = re.findall(r"P-\d\d", " ".join(pick.data["pages"][:4]))
        chosen = [number for number in dict.fromkeys(numbers) if number in handbook.CONTENTS and number not in seen]
        log("Chosen:", ", ".join(chosen) or "nothing")
        missing = [number for number in chosen if number not in handbook.PAGES]
        if missing:  # the list of contents knows this page, but the page is gone: stop, and do not guess
            log("This page is missing in the handbook:", ", ".join(missing))
            return NOTHING, answers
        if not chosen:
            break
        seen += chosen
        reply = llm.ask(READ, f"PAGES\n{handbook.text(seen)}\n\nQUESTION\n{question}", simple.SCHEMA)
        answers.append(reply)
        # An answer counts only with a source that we really gave to the model.
        if reply.data["known"] and set(reply.data["pages"]) & set(seen):
            return reply.data, answers
        log("Not enough evidence.")
    return NOTHING, answers


def solve_first(question, log):
    """The first version: the model writes searches, and the search compares words."""
    answers, found, searched = [], [], []
    for _ in range(ROUNDS):
        seen = f"These searches did not find the answer, so try other words: {'; '.join(searched)}" if searched else ""
        plan = llm.ask(PLAN.format(seen=seen), question, PLAN_SCHEMA)
        answers.append(plan)
        searches = plan.data["searches"][:3]
        searched += searches
        new = [number for text in searches for number in handbook.search(text) if number not in found]
        found += dict.fromkeys(new)
        log("Search:", "; ".join(searches))
        log("Found:", ", ".join(handbook.PAGES[number].split("\n")[0] for number in found))
        if not new:
            continue
        reply = llm.ask(FIRST, f"PAGES\n{handbook.text(found)}\n\nQUESTION\n{question}", simple.SCHEMA)
        answers.append(reply)
        # An answer counts only with a source that we really gave to the model.
        if reply.data["known"] and set(reply.data["pages"]) & set(found):
            return reply.data, answers
        log("Not enough evidence.")
    return NOTHING, answers


if __name__ == "__main__":
    simple.main(lambda question, args: solve(question, args.first))
