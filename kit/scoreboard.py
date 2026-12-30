"""The same scoreboard and the same verdict rule for all 30 agents."""
from dataclasses import dataclass

TIE = 2         # a difference of 1 or 2 correct answers is a tie
MUCH_LESS = 0.5  # a cost counts as better only at half the price or less


@dataclass
class Score:
    correct: int = 0
    total: int = 0
    calls: int = 0
    cost: float = 0.0
    seconds: float = 0.0

    def add(self, correct, total, answers, parallel=False):
        """Count one test case. Parallel calls take as long as the slowest one."""
        times = [answer.seconds for answer in answers] or [0.0]
        self.correct += correct
        self.total += total
        self.calls += len(answers)
        self.cost += sum(answer.cost for answer in answers)
        self.seconds += max(times) if parallel else sum(times)


def verdict(simple, agent):
    """Written before the first run, and never changed to help one side."""
    gap = agent.correct - simple.correct
    right = 0 if abs(gap) <= TIE else (1 if gap > 0 else -1)
    cheap = 0
    if agent.cost < simple.cost * MUCH_LESS:
        cheap = 1
    elif simple.cost < agent.cost * MUCH_LESS:
        cheap = -1
    if right * cheap == -1:
        return "Trade-off"
    return {1: "Agent wins", 0: "Tie", -1: "Simple wins"}[max(-1, min(1, right + cheap))]


def show(simple, agent):
    rows = [
        ("Correct", f"{simple.correct} of {simple.total}", f"{agent.correct} of {agent.total}"),
        ("Model calls", simple.calls, agent.calls),
        ("Cost", f"${simple.cost:.6f}", f"${agent.cost:.6f}"),
        ("Time", f"{simple.seconds:.1f} s", f"{agent.seconds:.1f} s"),
    ]
    print(f"\n{'':<14}{'SIMPLE':>14}{'AGENT':>14}")
    for name, left, right in rows:
        print(f"{name:<14}{left:>14}{right:>14}")
    if abs(simple.correct - agent.correct) <= TIE:
        print(f"\nCorrect answers: a tie. With {simple.total} cases, a gap of 1 or 2 proves nothing.")
    print(f"Verdict: {verdict(simple, agent)}")
