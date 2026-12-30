"""Agent version: the model finds the start and the goal of the question. Code follows the links."""
import argparse

import graph
from kit import cases, llm

SYSTEM = """You translate a question about DemoStore. Do not answer it.
Everything is connected like this: supplier - part - product - customer.
start_kind and start_name: the one thing that the question names. Copy the name exactly, letter by letter.
want: the kind of thing that the question asks for."""
KIND = {"type": "string", "enum": graph.STEPS}
SCHEMA = {
    "type": "object",
    "properties": {"start_kind": KIND, "start_name": {"type": "string"}, "want": KIND},
    "required": ["start_kind", "start_name", "want"],
    "additionalProperties": False,
}


def build(first=False):
    """Return the graph and the model answers that it took to read all papers."""
    answers = graph.read_papers()
    return graph.Graph({paper: answer.data for paper, answer in zip(graph.PAPERS, answers)}, first), answers


def solve(question, links, log=None):
    """Return the names, the model answers and the papers that prove it."""
    answer = llm.ask(SYSTEM, question, SCHEMA)
    start = links.find(answer.data["start_kind"], answer.data["start_name"])
    if log:
        log(f"Start: {answer.data['start_name']} ({answer.data['start_kind']})  Goal: {answer.data['want']}")
    if start is None:
        if log:
            log("This name is not in our papers.")
        return [], [answer], []
    names, papers = links.follow(start, answer.data["want"], log)
    return names, [answer], papers


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", type=int)
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    case = cases.load(__file__)[args.question - 1]
    print(case["question"])
    names, _, papers = solve(case["question"], build(args.first)[0], print)
    print("Answer:", ", ".join(names) or "nothing")
    print("Correct:", ", ".join(case["answer"]) or "nothing")
    print("Papers:", ", ".join(papers))
