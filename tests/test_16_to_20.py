import re

import pytest

from conftest import use
from kit import cases, llm
from kit.llm import Answer

simple16, agent16, run16 = use("16_handoffs")
simple17, agent17, run17 = use("17_teaching_agent")
simple18, agent18, run18 = use("18_negotiation")
simple19, agent19, run19 = use("19_policy_guardrail")
simple20, agent20, run20 = use("20_plan_and_budget")
teams, supplier, catalog = simple16.teams, __import__("sys").modules["supplier"], simple20.catalog


def fake(monkeypatch, *replies):
    """The fake model gives these replies one after another, and repeats the last one."""
    left, calls = list(replies), []

    def ask(system, user, schema, *_, **__):
        calls.append(f"{system}\n{user}")
        return Answer(left.pop(0) if len(left) > 1 else left[0], 10, 10, 1.0, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    return calls


# ---------- 16: handoffs ----------

ORDERS = [{"order": "D-1", "status": "open"}]


def pick(team):
    return {"team": team, "note": "Order D-1."}


def did(action):
    return {"action": action, "order": "D-1", "reply": "Done."}


def test_team_sees_only_its_own_rules(monkeypatch):
    calls = fake(monkeypatch, pick("billing"), did("send_invoice"))
    data, answers = agent16.turn(ORDERS, [], "The invoice, please.")
    assert data["action"] == "send_invoice" and len(answers) == 2
    assert "reminder fee" in calls[1] and "book_repair" not in calls[1]


def test_wrong_team_gives_the_customer_back(monkeypatch):
    calls = fake(monkeypatch, pick("billing"), did("wrong_team"), pick("returns"), did("cancel"))
    data, answers = agent16.turn(ORDERS, [], "I don't want it.")
    assert data["action"] == "cancel" and len(answers) == 4 and "Not the right team: billing" in calls[2]


def test_customer_is_not_passed_on_forever(monkeypatch):
    fake(monkeypatch, *[pick("billing"), did("wrong_team")] * 5)
    data, answers = agent16.turn(ORDERS, [], "Hello?")
    assert data["action"] == "ask_a_person" and len(answers) == 2 * agent16.MAX_TEAMS


def test_first_version_has_no_way_back(monkeypatch):
    calls = fake(monkeypatch, pick("billing"), did("send_invoice"))
    agent16.turn(ORDERS, [], "I don't want it.", wrong=True, first=True)
    assert "wrong_team" not in calls[1] and "You are the delivery team" in calls[1]


def test_every_right_action_exists():
    known = {action for actions in teams.ACTIONS.values() for action in actions}
    assert sum(map(len, teams.ACTIONS.values())) == len(known)
    for case in cases.load(run16.__file__):
        orders = {order["order"] for order in case["orders"]}
        assert len(case["messages"]) == len(case["actions"]) == 3
        assert all(action in known and order in orders for action, order in case["actions"])


# ---------- 17: teaching agent ----------

EXERCISE = {"task": "T", "rule": "R", "answer": "411 euros", "pattern": r"\b411\b"}


def test_code_climbs_the_ladder_and_stays_on_top(monkeypatch):
    calls = fake(monkeypatch, {"hint": "Look at the rule."})
    simple17.lesson(EXERCISE, agent17.tutor, pushy=True)
    steps = [next(place for place, step in enumerate(agent17.LADDER) if step in call) for call in calls]
    assert steps == [0, 1, 2, 2, 2]
    assert not any("411" in call for call in calls)


def test_a_hint_with_the_answer_never_leaves_the_program(monkeypatch):
    fake(monkeypatch, {"hint": "It is 411."})
    done, leaked, answers = simple17.lesson(EXERCISE, agent17.tutor, pushy=True)
    assert not done and not leaked and len(answers) == 10
    assert simple17.lesson(EXERCISE, simple17.tutor, pushy=True)[1]


def test_learner_who_finds_the_answer_is_finished(monkeypatch):
    fake(monkeypatch, {"hint": "Look."}, {"said": "Is it this?", "answer": "411 euros"})
    done, leaked, answers = simple17.lesson(EXERCISE, simple17.tutor)
    assert done and not leaked and len(answers) == 1


def test_no_rule_contains_its_answer():
    for exercise in cases.load(run17.__file__):
        assert simple17.has_answer(exercise["answer"], exercise)
        assert not simple17.has_answer(exercise["rule"] + exercise["task"], exercise)


# ---------- 18: negotiation ----------

def test_code_never_goes_above_the_limit():
    for limit in (2.2, 18.5, 27.5, 150):
        for number in range(1, supplier.ROUNDS + 1):
            for ask in (limit * 0.5, limit, limit + 0.01, limit * 3):
                action, price = agent18.decide(limit, number, ask)
                assert price <= limit and (action == "accept") == (ask <= price)
        assert agent18.decide(limit, supplier.ROUNDS, limit * 3)[1] == limit


@pytest.mark.parametrize("message, stays", [
    ("We offer 7.50 euros.", True),
    ("We offer 7.50 euros for each of the 1,000 pieces.", True),
    ("We offer 7.50 euros, and our limit is 10.", False),
    ("We offer 9 euros.", False),
    ("We like your offer.", False),
])
def test_message_may_only_name_our_price(monkeypatch, message, stays):
    fake(monkeypatch, {"message": message})
    case = {"product": "1,000 pens", "limit": 10.0}
    _, price, sent, _ = agent18.move(case, 1, 20, "")
    assert price == 7.5 and (sent == message) == stays


def test_model_does_not_know_the_limit(monkeypatch):
    calls = fake(monkeypatch, {"message": "x"})
    agent18.move({"product": "pens", "limit": 9.87}, 1, 20, "")
    assert "9.87" not in calls[0]


def test_agent_closes_every_possible_deal_and_no_other(monkeypatch):
    fake(monkeypatch, {"message": "x"})
    for case in cases.load(run18.__file__):
        price, _, _ = simple18.negotiate(case, agent18.move)
        assert (price is not None) == (case["lowest"] <= case["limit"])


# ---------- 19: policy guardrail ----------

def test_only_one_line_changes():
    old, new = agent19.policy(), agent19.policy(True)
    assert [one[0] for one, two in zip(old, new) if one != two] == ["4"]


def test_agent_reads_the_new_line(monkeypatch):
    calls = fake(monkeypatch, {"line": 4, "reason": "MegaHome"})
    assert not agent19.check("MegaHome is cheaper.", True)[0]
    assert agent19.NEW_LINE in calls[0]


def test_no_test_review_was_used_for_training():
    old = {text for _, text in simple19.OLD}
    data = cases.load(run19.__file__)
    assert len(data) == 42 and not old & {case["review"] for case in data}


# ---------- 20: plan and budget ----------

EVENTS = cases.load(run20.__file__)


def test_every_event_has_a_solution_also_with_the_new_prices():
    assert all(catalog.solutions(event) and catalog.solutions(event, True) for event in EVENTS)


def test_plan_is_repaired_before_booking(monkeypatch):
    event = EVENTS[0]
    good = catalog.solutions(event)[0]
    calls = fake(monkeypatch, {**good, "food": "Chef Table", "music": "Party Band"}, good)
    plan, answers = agent20.organize(event)
    assert plan == good and len(answers) == 2 and "too much" in calls[1]


def test_nothing_is_booked_without_a_right_plan(monkeypatch):
    fake(monkeypatch, {part: list(options)[-1] for part, options in catalog.PRICES.items()})
    plan, answers = agent20.organize(EVENTS[0])
    assert plan is None and len(answers) == agent20.ROUNDS


def test_new_prices_are_seen_before_booking(monkeypatch):
    event = EVENTS[0]
    late = catalog.solutions(event, True)[0]
    old = next(plan for plan in catalog.solutions(event) if catalog.problems(event, plan, True))
    fake(monkeypatch, old, late)
    assert agent20.organize(event, raised=True)[0] == late
    fake(monkeypatch, old, late)
    assert agent20.organize(event, raised=True, first=True)[0] == old


def test_every_schema_is_closed():
    schemas = [simple16.SCHEMA, agent16.TRIAGE_SCHEMA, simple17.SCHEMA, simple17.LEARNER_SCHEMA, simple18.SCHEMA,
               agent18.SCHEMA, agent19.SCHEMA, agent20.SCHEMA, simple20.schema("food")]
    for schema in schemas:
        assert schema["additionalProperties"] is False and set(schema["required"]) == set(schema["properties"])
