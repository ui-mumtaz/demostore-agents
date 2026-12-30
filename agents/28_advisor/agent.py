"""Agent version: two cheap opinions. Only if they are different, a stronger model may help once."""
import re

import settings
import simple
from kit import cases, llm

ASK = f"""{simple.SYSTEM}
A stronger colleague can help, but this costs 20 times as much. help: yes only if you are not sure."""
ASK_SCHEMA = {
    **simple.SCHEMA,
    "properties": {**simple.SCHEMA["properties"], "help": {"type": "string", "enum": ["yes", "no"]}},
    "required": ["rule", "category", "help"],
}


def turned():
    """The same rules in the other order, so that the second opinion does not simply repeat the first one."""
    head, _, rest = simple.RULES.partition("\n1. ")
    parts = re.split(r"\n(?=\d+\. )", "1. " + rest.strip())
    return head + "\n" + "\n".join(reversed(parts)) + "\n"


def solve(product, log=lambda *_: None, first=False):
    """Return the category and the model answers."""
    if first:  # before the fix: the cheap model says itself if it needs help
        answer = llm.ask(f"{ASK}\n\n{simple.RULES}", f"PRODUCT\n{product}", ASK_SCHEMA, 8000)
        answers, unsure = [answer], answer.data["help"] == "yes"
        log(f"{answer.model}: {answer.data['category']} (rule {answer.data['rule']}), help: {answer.data['help']}")
    else:
        answers = cases.each(lambda rules: simple.choose(product, rules=rules), [simple.RULES, turned()], 2)
        unsure = answers[0].data["category"] != answers[1].data["category"]
        log("\n".join(f"{answer.model}: {answer.data['category']} (rule {answer.data['rule']})" for answer in answers))
    if not unsure:
        return answers[0].data["category"], answers
    advice = simple.choose(product, model=settings.ADVISOR_MODEL)
    log(f"{advice.model}: {advice.data['category']} (rule {advice.data['rule']})")
    return advice.data["category"], [*answers, advice]


if __name__ == "__main__":
    simple.main(solve)
