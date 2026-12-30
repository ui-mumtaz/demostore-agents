import json
from concurrent.futures import ThreadPoolExecutor

import pytest

import settings
from kit import budget, llm
from kit.scoreboard import Score, verdict

TOKENS = {"fresh": 300, "output": 20, "cache_read": 0, "cache_write": 0}
SCHEMA = {"type": "object"}


def fake(monkeypatch, text='{"teams": ["delivery"]}', problem=None, tokens=TOKENS):
    calls = []

    def send(request):
        calls.append(request)
        return text, problem, dict(tokens)

    monkeypatch.setattr(llm, "_send_openai", send)
    monkeypatch.setattr(llm, "_send_claude", send)
    return calls


def test_prices_and_long_prompt_limits():
    assert budget.price("gpt-6-luna", 1_000_000 // 4, 0) == pytest.approx(0.025)
    assert budget.price("gpt-6-luna", 272_000, 0) == pytest.approx(0.0272)
    assert budget.price("gpt-6-luna", 272_001, 1000) == pytest.approx((272_001 * 0.2 + 750) / 1e6)
    assert budget.price("claude-haiku-5-5", 100_000, 0) == pytest.approx(0.01)
    # cached tokens count for the limit too
    assert budget.price("claude-haiku-5-5", 1, 0, cache_read=100_000) == pytest.approx((0.5 + 5000) / 1e6)


def test_replay_never_calls_a_model(monkeypatch):
    calls = fake(monkeypatch)
    with pytest.raises(llm.ReplayMissing):
        llm.ask("s", "u", SCHEMA)
    assert calls == [] and budget.spent() == 0


def test_live_answer_is_bought_once_then_replayed(monkeypatch):
    calls = fake(monkeypatch)
    monkeypatch.setenv("DEMO_LIVE", "1")
    first = llm.ask("s", "u", SCHEMA)
    monkeypatch.delenv("DEMO_LIVE")
    assert llm.ask("s", "u", SCHEMA) == first
    assert len(calls) == 1
    assert budget.spent() == pytest.approx((300 * 0.1 + 20 * 0.5) / 1e6)


def test_other_model_is_another_request(monkeypatch):
    calls = fake(monkeypatch)
    monkeypatch.setenv("DEMO_LIVE", "1")
    llm.ask("s", "u", SCHEMA)
    monkeypatch.setenv("DEMO_MODEL", settings.SECOND_MODEL)
    assert llm.ask("s", "u", SCHEMA).model == "claude-haiku-5-5"
    assert len(calls) == 2


def test_budget_stops_before_sending(monkeypatch):
    calls = fake(monkeypatch)
    monkeypatch.setenv("DEMO_LIVE", "1")
    budget.LEDGER.write_text(json.dumps({"cost": 9.9999}) + "\n")
    with pytest.raises(budget.BudgetError):
        llm.ask("s", "u", SCHEMA)
    assert calls == []


def test_parallel_calls_cannot_pass_the_budget():
    def hold(_):
        try:
            budget.reserve(1.0)
            return True
        except budget.BudgetError:
            return False

    with ThreadPoolExecutor(20) as pool:
        assert sum(pool.map(hold, range(40))) == 10


def test_bad_answer_is_paid_but_not_saved(monkeypatch):
    fake(monkeypatch, text="", problem="No full answer")
    monkeypatch.setenv("DEMO_LIVE", "1")
    with pytest.raises(llm.ModelError):
        llm.ask("s", "u", SCHEMA)
    assert budget.spent() > 0
    assert not llm._file("other").exists()


def test_unfinished_answer_can_be_counted(monkeypatch):
    fake(monkeypatch, text="", problem="No full answer")
    monkeypatch.setenv("DEMO_LIVE", "1")
    answer = llm.ask("s", "u", SCHEMA, unfinished_ok=True)
    assert answer.data is None and answer.cost > 0
    monkeypatch.delenv("DEMO_LIVE")
    assert llm.ask("s", "u", SCHEMA).data is None  # saved, so replay shows the same


def test_two_answers_in_one_reply(monkeypatch):
    fake(monkeypatch, text='{"teams": ["delivery"]}{"teams": ["orders"]}')
    monkeypatch.setenv("DEMO_LIVE", "1")
    assert llm.ask("s", "u", SCHEMA).data == {"teams": ["delivery"]}


def test_lost_connection_counts_the_worst_case(monkeypatch):
    def broken(request):
        raise TimeoutError

    monkeypatch.setattr(llm, "_send_openai", broken)
    monkeypatch.setenv("DEMO_LIVE", "1")
    with pytest.raises(TimeoutError):
        llm.ask("s", "u", SCHEMA)
    assert budget.spent() > 0.001


def test_missing_key_message_and_no_cost(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "ROOT", tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=\n")
    with pytest.raises(llm.ModelError, match="is empty"):
        llm._key("OPENAI_API_KEY")
    (tmp_path / ".env").write_text('OPENAI_API_KEY = "test-value"\n')
    assert llm._key("OPENAI_API_KEY") == "test-value"


@pytest.mark.parametrize("simple, agent, cost_simple, cost_agent, wanted", [
    (15, 17, 1, 1, "Tie"),
    (15, 18, 1, 1, "Agent wins"),
    (18, 15, 1, 1, "Simple wins"),
    (15, 16, 1, 0.4, "Agent wins"),
    (15, 16, 0.4, 1, "Simple wins"),
    (15, 19, 0.4, 1, "Trade-off"),
    (19, 15, 1, 0.4, "Trade-off"),
])
def test_verdict(simple, agent, cost_simple, cost_agent, wanted):
    assert verdict(Score(simple, 20, cost=cost_simple), Score(agent, 20, cost=cost_agent)) == wanted


def test_missing_key_costs_nothing(monkeypatch):
    def no_key(request):
        raise llm.ModelError("OPENAI_API_KEY is empty")

    monkeypatch.setattr(llm, "_send_openai", no_key)
    monkeypatch.setenv("DEMO_LIVE", "1")
    with pytest.raises(llm.ModelError):
        llm.ask("s", "u", SCHEMA)
    assert budget.spent() == 0


@pytest.mark.parametrize("status, paid", [(401, False), (429, False), (500, True)])
def test_provider_error_hides_its_text(monkeypatch, status, paid):
    class ProviderError(Exception):
        status_code = status

    def refused(request):
        raise ProviderError("Incorrect key: abc***xyz")

    monkeypatch.setattr(llm, "_send_openai", refused)
    monkeypatch.setenv("DEMO_LIVE", "1")
    with pytest.raises(llm.ModelError) as caught:
        llm.ask("s", "u", SCHEMA)
    assert str(caught.value) == f"HTTP {status} ProviderError"
    assert (budget.spent() > 0) is paid
