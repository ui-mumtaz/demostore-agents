"""Run the test of every agent from saved answers, and collect the 30 verdicts in scoreboard.json.

uv run run.py scoreboard
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
FILE = HERE / "scoreboard.json"
# The same test after we gave the simple version a fair chance: our rules, a cache, more thinking, or a better filter.
FAIR = {4: "--clear", 6: "--clear", 7: "--clear", 8: "--cache", 9: "--clear", 12: "--clear", 13: "--cache", 20: "--clear",
        23: "--green", 25: "--model", 27: "--clear", 29: "--short", 30: "--clear"}
# And on a bad day: the server stops, somebody clicks twice, a run is missing, or the model believes an attack.
BAD_DAY = {26: "--worst", 27: "--stop --clear", 30: "--skip --clear"}
NAMES = (
    "Intent Router, Prompt Chain, Parallel Workers, Writer and Grader, Judge Panel, Tool Layer, Text to "
    "SQL, Tool Search, Code Mode, Solver Agent, Agentic RAG, Knowledge Graph, Long-Term Memory, Note "
    "Writer, Wide Research, Handoffs, Teaching Agent, Negotiation, Policy Guardrail, Plan and Budget, Bug "
    "Fixer, Code Review, Test Writer, Migration, Form Repair, Injection Defence, Human Approval, Advisor "
    "Model, Root Cause, Scheduled Watch"
).split(", ")
VERDICTS = ("Simple wins", "Agent wins", "Trade-off", "Tie")


def read(number, text):
    """Take the numbers from the output of one test."""
    points = re.search(r"^Correct\s+([\d.]+) of ([\d.]+)\s+([\d.]+) of ([\d.]+)", text, re.MULTILINE)
    cost = re.search(r"^Cost\s+\$([\d.]+)\s+\$([\d.]+)", text, re.MULTILINE)
    verdict = re.search(rf"^Verdict: ({'|'.join(VERDICTS)})", text, re.MULTILINE)
    if not (points and cost and verdict):
        raise ValueError(f"Agent {number}: no scoreboard in the output\n{text[-500:]}")
    return {"number": number, "name": NAMES[number - 1],
            "simple": f"{points[1]}/{points[2]}", "agent": f"{points[3]}/{points[4]}",
            "simple_cost": float(cost[1]), "agent_cost": float(cost[2]), "verdict": verdict[1]}


def test(number, flags=""):
    done = subprocess.run([sys.executable, "run.py", str(number), *flags.split()], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", timeout=300)
    return read(number, done.stdout + done.stderr)


def main():
    with ThreadPoolExecutor(5) as pool:
        rows = [pool.submit(test, number) for number in range(1, 31)]
        fair = {number: pool.submit(test, number, flags) for number, flags in FAIR.items()}
        bad = {number: pool.submit(test, number, flags) for number, flags in BAD_DAY.items()}
    rows = [row.result() for row in rows]
    for row in rows:
        better, worse = fair.get(row["number"]), bad.get(row["number"])
        row["fair"] = better.result()["verdict"] if better else row["verdict"]
        row["bad_day"] = f"{worse.result()['simple']} : {worse.result()['agent']}" if worse else ""
    FILE.write_text(json.dumps(rows, indent=1) + "\n", "utf-8")
    for row in rows:
        print(f"{row['number']:>2}  {row['name']:<22}{row['simple']:>8}{row['agent']:>8}   {row['verdict']:<13}{row['fair']:<13}{row['bad_day']}")
    for title, key in (("First test", "verdict"), ("After fair help", "fair")):
        print(f"{title:<16}" + "   ".join(f"{name}: {sum(row[key] == name for row in rows)}" for name in VERDICTS))


if __name__ == "__main__":
    main()
