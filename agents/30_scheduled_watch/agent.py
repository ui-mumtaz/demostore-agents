"""Agent version: it remembers every notice that it has handled. The clock is not important anymore."""
import json
from datetime import datetime
from pathlib import Path

import simple


def load(file):
    return json.loads(Path(file).read_text("utf-8")) if Path(file).exists() else {}


def save(file, state):
    """First a draft, then the real name, like agent 24."""
    draft = Path(file).with_suffix(".tmp")
    draft.write_text(json.dumps(state, indent=1), "utf-8")
    draft.replace(file)


def run(now, state, first=False, keep=lambda state: None):
    """One morning. state: what we remember. keep: save the state after every single warning."""
    if first:  # before the fix: remember only the time of the last run
        since = state.get("last", "2026-11-01T00:00")
        new = [notice for notice in simple.listed(now) if notice["published"] > since]
        state["last"] = now.isoformat(timespec="minutes")
        return [(notice["id"], simple.warn(notice)) for notice in new if simple.ours(notice)]
    handled, warnings = state.setdefault("handled", []), []
    for notice in simple.listed(now):
        if notice["id"] in handled:
            continue
        if simple.ours(notice):
            warnings.append((notice["id"], simple.warn(notice)))
        handled.append(notice["id"])
        keep(state)
    return warnings


if __name__ == "__main__":
    simple.main(run)
