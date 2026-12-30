"""Agent version: three judges read each pair in both orders. No agreement means a person decides."""
import sys
from concurrent.futures import ThreadPoolExecutor

import simple
from kit import cases

FOCUS = {
    "facts": "You look first at the facts: does a reply say anything that the policy does not say?",
    "complete": "You look first at the questions: does a reply leave out something the customer asked?",
    "promises": "You look first at promises: does a reply promise or ask for something that is not allowed?",
}
TURN = {"A": "B", "B": "A", "equal": "equal"}


def vote(first, swapped):
    """A judge has a vote only if the verdict stays the same when the replies change places."""
    return first if first == TURN[swapped] else "no vote"


def decide(case, base=simple.SYSTEM, schema=simple.SCHEMA):
    """Return A, B or person, the model answers and the three votes."""
    m, a, b = case["message"], case["a"], case["b"]
    with ThreadPoolExecutor(6) as pool:
        jobs = {}
        for name, focus in FOCUS.items():
            system = f"{base}\n\n{focus}"
            jobs[name] = (pool.submit(simple.judge, m, a, b, system, schema), pool.submit(simple.judge, m, b, a, system, schema))
        answers = {name: [job.result() for job in pair] for name, pair in jobs.items()}
    votes = {name: vote(*(answer.data["better"] for answer in pair)) for name, pair in answers.items()}
    return count(list(votes.values())), [answer for pair in answers.values() for answer in pair], votes


def count(votes):
    """Two votes for one reply and none for the other. Everything else goes to a person."""
    for winner, other in (("A", "B"), ("B", "A")):
        if votes.count(winner) >= 2 and other not in votes:
            return winner
    return "person"


if __name__ == "__main__":
    case = cases.load(__file__)[int(sys.argv[1]) - 1]
    result, _, votes = decide(case)
    print("Customer:", case["message"], "\nA:", case["a"], "\nB:", case["b"], "\n")
    for name, choice in votes.items():
        print(f"{name:<10}{choice}")
    print("Verdict:", result)
