import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def use(folder):
    """Load simple.py, agent.py and test_run.py of one agent. All agents use the same file names."""
    names = ("simple", "agent", "test_run")
    for name in names:
        sys.modules.pop(name, None)
    sys.path.insert(0, str(ROOT / "agents" / folder))
    try:
        return [importlib.import_module(name) for name in names]
    finally:
        sys.path.pop(0)


@pytest.fixture(autouse=True)
def safe(tmp_path, monkeypatch):
    """No test may use a key, the network, the real ledger or the real saved answers."""
    from kit import budget, llm

    def blocked(request):
        raise AssertionError("a test tried to call a real model")

    monkeypatch.setattr(llm, "_send_openai", blocked)
    monkeypatch.setattr(llm, "_send_claude", blocked)
    monkeypatch.setattr(llm, "REPLAY", tmp_path)
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "spend.jsonl")
    monkeypatch.setattr(budget, "_reserved", 0.0)
    for name in ("DEMO_LIVE", "DEMO_MODEL", "DEMO_AGENT"):
        monkeypatch.delenv(name, raising=False)
