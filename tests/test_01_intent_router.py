from conftest import use
from kit.llm import Answer

simple, agent, _ = use("01_intent_router")


def fake_model(monkeypatch, teams):
    calls = []

    def ask(system, user, schema):
        calls.append(user)
        return Answer({"teams": teams}, 300, 20, 0.00004, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(simple.llm, "ask", ask)
    return calls


def test_sure_message_needs_no_model(monkeypatch):
    calls = fake_model(monkeypatch, ["products"])
    teams, answer, _ = agent.route("Where is my parcel?", limit=0.0)
    assert teams == ["delivery"] and answer is None and calls == []


def test_doubtful_message_goes_to_the_model(monkeypatch):
    calls = fake_model(monkeypatch, ["payments", "delivery", "delivery"])
    teams, answer, _ = agent.route("Where is my parcel?", limit=1.01)
    assert teams == ["delivery", "payments"] and answer and len(calls) == 1


def test_unknown_words_are_never_sure():
    model, limit = agent.train()
    assert model.predict_proba(["zzz qqq xxx"])[0].max() < limit


def test_choose_limit():
    assert agent.choose_limit([(0.9, True), (0.5, True), (0.3, False)]) == 0.5
    assert agent.choose_limit([(0.9, False)]) == 1.01


def test_training_and_test_messages_are_different():
    import json
    from pathlib import Path
    texts, teams = agent.load_training()
    cases = [json.loads(x) for x in Path(agent.__file__).with_name("data.jsonl").open(encoding="utf-8")]
    assert len(cases) == 20 and not {c["message"].lower() for c in cases} & {t.lower() for t in texts}
    assert set(teams) == {*simple.TEAMS, "unclear"}


def test_two_problems_go_to_the_model(monkeypatch):
    calls = fake_model(monkeypatch, ["account", "delivery"])
    message = "Where is my parcel? Also, I forgot my password."
    assert agent.route(message, fixed=False)[1] is None  # the first version misses it
    assert agent.route(message)[1] and len(calls) == 1


def test_split():
    assert agent.split("Where is it? Also, I paid twice.") == ["Where is it", "Also, I paid twice."]
    assert agent.split("Cancel this, and tell me why") == ["Cancel this", "tell me why"]
