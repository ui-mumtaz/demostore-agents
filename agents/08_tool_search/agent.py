"""Agent version: find the 5 best matches first, then load only their definitions."""
import argparse

from sklearn.feature_extraction.text import TfidfVectorizer

import simple
import tools
from kit import cases, llm

NAMES = list(tools.TOOLS)
CATALOG = f"""An employee needs one internal tool of DemoStore. Here are the names of all tools.
Pick up to 5 that could fit, the best one first. Copy the names exactly.

{", ".join(NAMES)}"""
CATALOG_SCHEMA = {
    "type": "object",
    "properties": {"names": {"type": "array", "items": {"type": "string"}}},
    "required": ["names"],
    "additionalProperties": False,
}

search_words = TfidfVectorizer(sublinear_tf=True)
index = search_words.fit_transform(f"{name.replace('_', ' ')}. {tools.TOOLS[name]['description']}" for name in NAMES)


def search(request, count=5):
    """The tools with the most words in common. No model needed."""
    points = (index @ search_words.transform([request]).T).toarray().ravel()
    best = sorted(range(len(NAMES)), key=lambda place: -points[place])[:count]
    return [NAMES[place] for place in best if points[place] > 0]


def choose(request, first=False, log=None):
    """Return the name of the tool and the model answers."""
    answers = []
    if first:  # the first version: compare words
        found = search(request)
    else:  # the fix: the model reads the 200 short names, not the 200 long definitions
        answers.append(llm.ask(CATALOG, request, CATALOG_SCHEMA))
        found = [name for name in answers[0].data["names"] if name in tools.TOOLS][:5]
    if log:
        log("Found:", found)
    if not found:
        return "none", answers
    tool, more = simple.choose(request, found)
    return tool, answers + more


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=int)
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    case = cases.load(__file__)[args.request - 1]
    print(case["request"])
    tool, answers = choose(case["request"], args.first, print)
    print(f"Tool: {tool}\nInput tokens: {sum(a.input_tokens for a in answers)}  Cost: ${sum(a.cost for a in answers):.6f}")
