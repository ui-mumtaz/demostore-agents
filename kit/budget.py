"""Counts every paid call and stops before the budget is passed."""
import json
import threading
from pathlib import Path

import settings

LEDGER = Path(__file__).parent.parent / "spend.jsonl"
_lock = threading.Lock()
_reserved = 0.0


class BudgetError(RuntimeError):
    pass


def price(model, fresh, output, cache_read=0, cache_write=0):
    """Cost of one call in dollars. All input tokens count for the long-prompt limit."""
    table = settings.PRICES[model]
    total_input = fresh + cache_read + cache_write
    p_in, p_out, p_read, p_write = table["long" if total_input > table["limit"] else "short"]
    dollars = fresh * p_in + output * p_out + cache_read * p_read + cache_write * p_write
    return dollars / 1_000_000


def spent():
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(line)["cost"] for line in LEDGER.read_text("utf-8").splitlines())


def reserve(worst_case):
    """Hold the highest possible cost before a call is sent."""
    global _reserved
    with _lock:
        used = spent() + _reserved
        if used + worst_case > settings.BUDGET_USD:
            raise BudgetError(f"Budget stop: ${used:.4f} of ${settings.BUDGET_USD:.2f} is used or held.")
        _reserved += worst_case


def settle(worst_case, cost, agent, model):
    """Replace the held amount with the real cost."""
    global _reserved
    with _lock:
        _reserved -= worst_case
        if cost:
            with LEDGER.open("a", encoding="utf-8") as file:
                file.write(json.dumps({"agent": agent, "model": model, "cost": cost}) + "\n")
