"""Take the eight agents exactly as they are, and make them work side by side.

Every agent folder has its own simple.py and agent.py. So we load one folder, keep it, and clean the table for the next one.
"""
import importlib
import sys
from pathlib import Path

AGENTS = Path(__file__).parent.parent / "agents"
OWN = ("simple", "agent", "store", "handbook", "teams", "desk")  # file names inside the agent folders


def load(number):
    folder = str(next(AGENTS.glob(f"{number:02d}_*")))
    for name in OWN:
        sys.modules.pop(name, None)
    sys.path.insert(0, folder)
    try:
        return importlib.import_module("agent")
    finally:
        sys.path.remove(folder)
        for name in OWN:
            sys.modules.pop(name, None)


router, tools, rag, memory, notes, handoff, defence, approval = (load(number) for number in (1, 6, 11, 13, 14, 16, 26, 27))
