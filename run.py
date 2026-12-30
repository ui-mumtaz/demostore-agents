"""Run any agent.

uv run run.py 1                          test both versions, from saved answers
uv run run.py 1 --live                   buy the missing answers (needs a key)
uv run run.py 1 agent "Where is my parcel?"
uv run run.py spend                      money spent so far
uv run run.py room                       start the Agent Control Room
uv run run.py room test                  12 emails: one prompt against the connected system
uv run run.py scoreboard                 all 30 verdicts
"""
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "spend":
        from kit import budget
        import settings
        print(f"Spent ${budget.spent():.4f} of ${settings.BUDGET_USD:.2f}")
        return
    if "--live" in args:
        args.remove("--live")
        os.environ["DEMO_LIVE"] = "1"
    if "--claude" in args:
        args.remove("--claude")
        import settings
        os.environ["DEMO_MODEL"] = settings.SECOND_MODEL

    if args[0] in ("room", "scoreboard"):
        os.environ["DEMO_AGENT"] = "control_room"
        name = "scoreboard" if args[0] == "scoreboard" else "test_run" if args[1:2] == ["test"] else "server"
        sys.argv = [f"{name}.py", *args[1:]]
        sys.path.insert(0, str(ROOT))
        return runpy.run_module(f"control_room.{name}", run_name="__main__")

    folder = next((ROOT / "agents").glob(f"{int(args[0]):02d}_*"), None)
    if folder is None:
        sys.exit(f"Agent {args[0]} is not built yet.")
    os.environ["DEMO_AGENT"] = folder.name
    script = "test_run"
    if len(args) > 1 and args[1] in ("simple", "agent"):
        script = args.pop(1)
    sys.path.insert(0, str(folder))
    sys.argv = [f"{script}.py", *args[1:]]
    try:
        runpy.run_path(str(folder / f"{script}.py"), run_name="__main__")
    except Exception as error:
        from kit.budget import BudgetError
        from kit.llm import ModelError, ReplayMissing
        if type(error).__name__ == "DockerError":
            sys.exit(f"DockerError: {error}")
        if isinstance(error, (BudgetError, ModelError, ReplayMissing)):
            sys.exit(f"{type(error).__name__}: {error}")
        raise


if __name__ == "__main__":
    main()
