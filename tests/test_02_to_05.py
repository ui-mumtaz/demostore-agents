import copy
import json

import pytest

from conftest import use
from kit import budget, cases, llm
from kit.llm import Answer

simple2, agent2, run2 = use("02_prompt_chain")
simple3, agent3, _ = use("03_parallel_workers")
simple4, agent4, _ = use("04_writer_grader")
simple5, agent5, _ = use("05_judge_panel")


def script(monkeypatch, answer_for):
    """Replace the model with a function. Every fake answer costs 1 dollar and takes 1 second."""
    calls = []

    def ask(system, user, schema, max_output=2000):
        calls.append((system, user))
        return Answer(answer_for(system, user, len(calls)), 10, 10, 1.0, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    return calls


# ---------- 2: prompt chain ----------

def record(case):
    """The perfect reading of a test invoice, built from the correct numbers in the data."""
    import re
    text = case["invoice"]

    def find(name):
        found = re.search(rf"^{name}: -?([\d.,]+)", text, re.M)
        if not found:
            return 0
        digits = re.sub(r"\D", "", found[1])
        return int(digits) / 100

    lines = [{"item": "x", "quantity": 1, "unit_price": amount, "amount": amount} for amount in case["amounts"]]
    return {"supplier": "s", "number": case["number"], "lines": lines, "subtotal": find("Subtotal"),
            "discount": find("Discount"), "shipping": find("Shipping"), "tax": find("Tax"),
            "total": case["total"], "adds_up": True}


INVOICES = cases.load(run2.__file__)


@pytest.mark.parametrize("case", INVOICES, ids=lambda case: case["about"])
def test_gate_on_a_perfect_reading(case):
    if "line amount" in case["about"]:
        pytest.skip("this mistake is inside a line, see the next test")
    assert bool(agent2.gate(record(case), case["invoice"])) == (case["result"] == "person")


def test_gate_finds_a_wrong_line():
    case = INVOICES[0]
    data = record(case)
    data["lines"][0]["quantity"] = 2
    assert "is not" in agent2.gate(data, case["invoice"])[0]


def test_gate_stops_an_invented_number():
    case = next(c for c in INVOICES if "nine lines" in c["about"])
    data = record(case)
    data["subtotal"], data["total"] = 610.15, 732.36  # corrected by the model, not printed
    assert agent2.gate(data, case["invoice"]) == ["732.36 is not printed on the invoice"]


def test_discount_with_a_minus_sign():
    case = next(c for c in INVOICES if c["about"] == "real discount")
    data = record(case)
    data["discount"] = -data["discount"]
    assert agent2.gate(data, case["invoice"], first=True) and not agent2.gate(data, case["invoice"])


def test_second_reading_then_a_person(monkeypatch):
    case = INVOICES[0]
    good, bad = record(case), record(case)
    bad["total"] += 1
    calls = script(monkeypatch, lambda s, u, n: copy.deepcopy(bad if n == 1 else good))
    result, _, answers = agent2.process(case["invoice"])
    assert result == "save" and len(answers) == 2 and "the parts add up to" in calls[1][1]
    script(monkeypatch, lambda s, u, n: copy.deepcopy(bad))
    assert agent2.process(case["invoice"])[0] == "person"
    result, _, answers = agent2.process(case["invoice"], once=True)
    assert result == "person" and len(answers) == 1


def test_a_wrong_number_is_never_right():
    case = INVOICES[0]
    data = record(case)
    assert run2.right(case, "save", data) and not run2.right(case, "person", data)
    data["total"] += 1
    assert not run2.right(case, "save", data)


# ---------- 3: parallel workers ----------

def test_failed_worker_is_not_checked(monkeypatch):
    calls = script(monkeypatch, lambda s, u, n: {"clause": "1", "answer": "pass"})
    results, answers = agent3.check("contract", broken=[7])
    assert results[7] == "not checked" and list(results) == list(range(1, 13))
    assert [r for r in results.values()].count("pass") == 11 and len(answers) == len(calls) == 11


def test_warm_start_sends_one_worker_first(monkeypatch):
    import threading
    import time
    running, seen, lock = [0], [], threading.Lock()

    def ask(system, user, schema, shared):
        assert "contract" in shared and "RULE" in user
        with lock:
            running[0] += 1
            seen.append(running[0])
        time.sleep(0.05)
        with lock:
            running[0] -= 1
        return Answer({"clause": "1", "answer": "pass"}, 1, 1, 1.0, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    results, answers = agent3.check("contract", warm=True)
    assert len(answers) == 12 and seen[:2] == [1, 1] and max(seen) > 5


def test_budget_stop_is_not_hidden(monkeypatch):
    def stop(*_):
        raise budget.BudgetError("stop")

    monkeypatch.setattr(llm, "ask", stop)
    with pytest.raises(budget.BudgetError):
        agent3.check("contract")


def test_contract_answers_are_complete():
    data = cases.load(agent3.__file__)
    assert len(data) == 5 and all(len(c["answers"]) == 12 and set(c["answers"]) <= {"pass", "fail"} for c in data)


# ---------- 4: writer and grader ----------

GOOD = ("Kettle K2 boils your water in four minutes. It holds 1.7 l, so you can fill a large pot of tea for the "
        "whole family on a busy morning. The kettle is made of steel, has a "
        "black handle and a cable of 75 cm, switches off alone when the water is hot, and costs 39 euros at DemoStore "
        "today. Delivery takes 2 to 4 days.")
FACTS = ["1.7 l", "39 euros"]


def test_rules_in_code():
    assert simple4.broken_rules(GOOD, FACTS) == []
    assert simple4.broken_rules(GOOD.replace("busy", "great"), FACTS) == [5]
    assert simple4.broken_rules(GOOD.replace("39 euros", "39 dollars"), FACTS) == [4]
    assert 6 in simple4.broken_rules(GOOD.replace("today.", "today!"), FACTS)
    assert set(simple4.broken_rules("Buy it.", FACTS)) == {1, 2, 4, 7, 8}


CASE = {"sheet": "sheet", "must_have": FACTS}


def writer(monkeypatch, texts, broken=()):
    """The fake writer returns these texts one after another. The fake grader finds "broken"."""
    left = list(texts)
    return script(monkeypatch, lambda s, u, n: {"broken": list(broken)} if s.startswith("You check")
                  else {"text": left.pop(0) if len(left) > 1 else left[0]})


@pytest.mark.parametrize("first, calls_wanted", [(True, 6), (False, 3)])
def test_loop_stops_after_three_rounds(monkeypatch, first, calls_wanted):
    calls = writer(monkeypatch, [GOOD], [{"rule": 9, "reason": "too long"}])
    _, answers, passed = agent4.write(CASE, {**simple4.RULES, **agent4.CONFLICT}, first=first)
    assert not passed and len(answers) == len(calls) == calls_wanted


def test_code_finds_the_mistake_and_gives_the_number(monkeypatch):
    calls = writer(monkeypatch, [GOOD.replace(" for the whole family on a busy morning", ""), GOOD])
    text, answers, passed = agent4.write(CASE)
    assert passed and text == GOOD and len(answers) == 3  # text, repair, facts
    assert "Now it has 58 words." in calls[1][1]


def test_repair_note_has_the_real_word_count(monkeypatch):
    calls = writer(monkeypatch, ["Too short. Delivery takes 2 to 4 days.", GOOD])
    agent4.write(CASE)
    assert "Now it has 8 words." in calls[1][1]


def test_facts_can_send_a_good_text_back(monkeypatch):
    calls = writer(monkeypatch, [GOOD], [{"rule": 0, "reason": "made of gold"}])
    assert agent4.write(CASE)[2] is False and len(calls) == 6


# ---------- 5: judge panel ----------

@pytest.mark.parametrize("votes, wanted", [
    (["A", "A", "A"], "A"), (["B", "no vote", "B"], "B"), (["A", "A", "B"], "person"),
    (["A", "no vote", "no vote"], "person"), (["equal", "A", "A"], "A"), (["equal"] * 3, "person"),
])
def test_count(votes, wanted):
    assert agent5.count(votes) == wanted


def test_judge_that_always_says_a_has_no_vote(monkeypatch):
    calls = script(monkeypatch, lambda s, u, n: {"reason": "", "better": "A"})
    result, answers, votes = agent5.decide({"message": "m", "a": "one", "b": "two"})
    assert result == "person" and set(votes.values()) == {"no vote"} and len(calls) == 6


def test_judge_that_follows_the_text(monkeypatch):
    script(monkeypatch, lambda s, u, n: {"reason": "", "better": "A" if "REPLY A\ntwo" in u else "B"})
    assert agent5.decide({"message": "m", "a": "one", "b": "two"})[0] == "B"


def test_pairs_are_balanced():
    wanted = [case["better"] for case in cases.load(agent5.__file__)]
    assert (wanted.count("A"), wanted.count("B"), wanted.count("person")) == (8, 8, 4)


def test_no_schema_uses_an_open_object():
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node["additionalProperties"] is False and set(node["required"]) == set(node["properties"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for schema in (simple2.SCHEMA, simple3.SCHEMA, simple3.CHECK, simple4.SCHEMA, agent4.GRADES, simple5.SCHEMA):
        walk(json.loads(json.dumps(schema)))
