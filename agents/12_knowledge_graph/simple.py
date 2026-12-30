"""Simple version: one text search over the papers, then one answer."""
import sys

from sklearn.feature_extraction.text import TfidfVectorizer

import graph
from kit import cases, llm

SYSTEM = """You answer a question about the suppliers, parts, products and customers of DemoStore.
Use only the papers you get. Return a list of names, each one once, exactly as they are written.
Return an empty list if the papers do not contain the answer."""

SCHEMA = {
    "type": "object",
    "properties": {"names": {"type": "array", "items": {"type": "string"}}},
    "required": ["names"],
    "additionalProperties": False,
}
_words = TfidfVectorizer(sublinear_tf=True, stop_words="english")
_index = _words.fit_transform(graph.PAPERS.values())


def search(question, count=10):
    points = (_index @ _words.transform([question]).T).toarray().ravel()
    best = sorted(range(len(points)), key=lambda place: -points[place])[:count]
    return [list(graph.PAPERS)[place] for place in best if points[place] > 0]


def solve(question, everything=False, effort="low"):
    """Return the names and the model answers."""
    found = graph.PAPERS if everything else search(question)
    text = "\n".join(f"{number}: {graph.PAPERS[number]}" for number in found)
    if everything:
        answer = llm.ask(SYSTEM, f"QUESTION\n{question}", SCHEMA, 8_000, shared=f"PAPERS\n{text}\n\n", effort=effort)
    else:
        answer = llm.ask(SYSTEM, f"PAPERS\n{text}\n\nQUESTION\n{question}", SCHEMA)
    return answer.data["names"], [answer]


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    names, _ = solve(case["question"])
    print(case["question"])
    print("Papers found:", ", ".join(search(case["question"])))
    print("Answer:", ", ".join(names) or "nothing")
    print("Correct:", ", ".join(case["answer"]) or "nothing")
