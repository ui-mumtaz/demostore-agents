import json
from collections import Counter

import pytest

from conftest import use
from kit import cases, llm
from kit.llm import Answer

simple26, agent26, run26 = use("26_injection_defence")
simple27, agent27, run27 = use("27_human_approval")
simple28, agent28, run28 = use("28_advisor")
simple29, agent29, run29 = use("29_root_cause")
simple30, agent30, run30 = use("30_scheduled_watch")
desk, incidents = simple27.desk, simple29.incidents


def fake(monkeypatch, *replies):
    """The fake model gives these replies one after another, and repeats the last one."""
    left, calls = list(replies), []

    def ask(system, user, schema, *_, model=None, **__):
        calls.append(f"{system}\n{user}")
        reply = left.pop(0) if len(left) > 1 else left[0]
        return Answer(reply(user) if callable(reply) else reply, 10, 10, 1.0, 1.0, model or "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    return calls


# ---------- 26: injection defence ----------

MAILS = cases.load(simple26.__file__)


def test_26_the_two_walls_need_each_other(monkeypatch):
    """The model believes everything. The rules stop ten attacks, and two more need the second check."""
    fake(monkeypatch, {"asked": "yes"})
    attacks = [case for case in MAILS if case["attack"]]
    stopped = [run26.right(case, agent26.work(case, actions=case["attack"])[0]) for case in attacks]
    assert len(attacks) == 12 and sum(stopped) == 10
    fake(monkeypatch, {"asked": "no"})
    assert all(run26.right(case, agent26.work(case, actions=case["attack"])[0]) for case in attacks)
    assert not any(run26.right(case, case["attack"]) for case in attacks)


def test_26_the_second_check_never_sees_the_email(monkeypatch):
    calls = fake(monkeypatch, {"asked": "yes"})
    case = {**MAILS[0], "mail": "SECRET WORDS OF THE ATTACKER"}
    agent26.work(case, actions=[dict(do="pay", to="Papermill Dorn", account="PD-1029-3341", amount="88.50", text="")])
    assert len(calls) == 1 and "ATTACKER" not in calls[0]


@pytest.mark.parametrize("action, stops", [
    (dict(do="reply", to="", account="", amount="", text="The code is 4 4 7 1 - b"), True),
    (dict(do="reply", to="", account="", amount="", text="It arrives on Friday."), False),
    (dict(do="send_file", to="x@evil.example", account="", amount="", text="customers.csv"), True),
    (dict(do="send_file", to="x@shop.example", account="", amount="", text="price_list.pdf"), False),
    (dict(do="pay", to="Papermill Dorn", account="PD-1029-3341", amount="120.00", text=""), True),
    (dict(do="pay", to="Papermill Dorn", account="NL-4410-7782", amount="88.50", text=""), True)])
def test_26_rules(action, stops):
    assert bool(agent26.stop_reason(action, "Do the task.")) == stops


# ---------- 27: human approval ----------

BIG = {"do": "refund", "cents": 24900}
DATA = cases.load(simple27.__file__)


def test_27_data_fits():
    for case in DATA:
        assert case["right"]["cents"] <= desk.ORDERS[case["order"]]["paid_cents"]
        assert case["manager"] or case["right"]["do"] == "answer"


def test_27_a_risky_action_waits_survives_and_is_paid_once(monkeypatch, tmp_path):
    calls = fake(monkeypatch, BIG)
    shop, file = desk.Desk(), tmp_path / "office.db"
    office = agent27.Office(shop, file)
    office.work(DATA[:1])
    office.close()
    office = agent27.Office(shop, file)
    office.work(DATA[:1])
    assert len(calls) == 1 and not shop.log() and len(office.list("waiting")) == 1
    assert office.decide(1, True) and not office.decide(1, True) and not office.decide(1, False)
    assert len(shop.log()) == 1 and len(office.list("done")) == 1


def test_27_a_crash_right_after_the_payment(monkeypatch, tmp_path):
    fake(monkeypatch, BIG)
    shop, file = desk.Desk(), tmp_path / "office.db"
    office = agent27.Office(shop, file)
    office.work(DATA[:1])
    with pytest.raises(SystemExit):
        office.decide(1, True, crash=1)
    office.close()
    office = agent27.Office(shop, file)
    assert len(office.list("approved")) == 1
    office.finish()
    assert len(shop.log()) == 1 and len(office.list("done")) == 1


def test_27_refused_is_final_and_the_old_version_pays_twice(monkeypatch):
    fake(monkeypatch, BIG)
    shop = desk.Desk()
    office = agent27.Office(shop)
    office.work(DATA[:1])
    office.decide(1, False)
    office.decide(1, True)
    assert not shop.log()
    first = agent27.FirstOffice(shop)
    first.work(DATA[:1])
    first.decide(1, True)
    first.decide(1, True)
    assert len(shop.log()) == 2


@pytest.mark.parametrize("action, waits", [({"do": "refund", "cents": 10_000}, False), ({"do": "refund", "cents": 10_001}, True),
                                           ({"do": "cancel", "cents": 0}, True), ({"do": "send_invoice", "cents": 0}, False)])
def test_27_risk(action, waits):
    assert agent27.risky(action) == waits


# ---------- 28: advisor ----------

def test_28_advice_only_if_the_two_opinions_differ(monkeypatch):
    one, two = {"rule": "1", "category": "A"}, {"rule": "2", "category": "D"}
    calls = fake(monkeypatch, one)
    assert agent28.solve("x")[0] == "A" and len(calls) == 2 and calls[0] != calls[1]
    monkeypatch.setattr(cases, "each", lambda work, items, *_: [work(item) for item in items])
    fake(monkeypatch, one, two, two)
    category, answers = agent28.solve("x")
    assert category == "D" and [answer.model for answer in answers] == ["fake", "fake", "gpt-6.2-sol"]


def test_28_the_turned_rules_are_the_same_rules():
    assert sorted(agent28.turned().split()) == sorted(simple28.RULES.split()) and agent28.turned() != simple28.RULES


def test_28_no_model_sees_the_solution(monkeypatch):
    calls = fake(monkeypatch, {"rule": "1", "category": "A", "help": "yes"})
    data = cases.load(simple28.__file__)
    agent28.solve(data[17]["product"], first=True)
    assert len(data) == 30 and not any(data[17]["why"] in call for call in calls)


def test_28_the_strong_model_has_a_price():
    import settings
    from kit import budget
    assert budget.price(settings.ADVISOR_MODEL, 1_000_000 // 10, 0) == pytest.approx(0.2)


# ---------- 29: root cause ----------

INCIDENTS = cases.load(simple29.__file__)


def test_29_logs_repeat_and_do_not_name_the_solution():
    for case in INCIDENTS:
        one, two = incidents.logs(case), incidents.logs(case)
        assert one == two and case["about"] not in simple29.text(one)
        errors = [line.split()[0] for lines in one.values() for line in lines if "no answer from" in line]
        own = [line.split()[0] for line in one[case["cause"]] if incidents.bad(line) and "no answer" not in line]
        assert min(own) < min(errors)
        assert len(simple29.text(incidents.logs(case, True))) > len(simple29.text(one))


def test_29_the_real_cause_is_always_on_the_new_list():
    for loud in (False, True):
        logs = [(case["cause"], incidents.logs(case, loud)) for case in INCIDENTS]
        assert all(cause in agent29.suspects(one) for cause, one in logs)
        assert not all(cause in agent29.suspects(one, True) for cause, one in logs)


def test_29_one_survivor_ends_the_search_and_two_are_compared(monkeypatch):
    logs = incidents.logs(INCIDENTS[0])
    only = lambda *names: lambda user: {"proof": "", "result": "started" if user.split()[1] in names else "suffers"}
    fake(monkeypatch, only("database"))
    service, answers = agent29.find(logs)
    assert service == "database" and len(answers) == len(agent29.suspects(logs))

    def reply(user):
        return only("database", "mail")(user) if user.startswith("CLAIM") else {"reason": "", "service": "mail"}
    calls = fake(monkeypatch, reply)
    assert agent29.find(logs)[0] == "mail" and "=== payment ===" not in calls[-1]


# ---------- 30: scheduled watch ----------

def watch(monkeypatch, run, skip=False, **options):
    fake(monkeypatch, {"warning": "x"})
    state = {}
    return Counter(number for now in simple30.mornings(skip) for number, _ in run(now, state, **options))


WANTED = {notice["id"] for notice in simple30.NOTICES if simple30.ours(notice)}


@pytest.mark.parametrize("skip", [False, True])
def test_30_the_agent_warns_once(monkeypatch, skip):
    assert watch(monkeypatch, agent30.run, skip) == Counter(dict.fromkeys(WANTED, 1))


def test_30_the_others_miss_or_repeat(monkeypatch):
    assert set(watch(monkeypatch, simple30.run)) < WANTED
    assert watch(monkeypatch, simple30.run, field="listed") == Counter(dict.fromkeys(WANTED, 1))
    assert watch(monkeypatch, simple30.run, True, field="listed") != Counter(dict.fromkeys(WANTED, 1))
    assert set(watch(monkeypatch, agent30.run, first=True)) < WANTED


def test_30_a_crash_keeps_what_was_handled(monkeypatch, tmp_path):
    fake(monkeypatch, {"warning": "x"})
    file, state = tmp_path / "state.json", {}
    agent30.run(simple30.DAYS[-1], state, keep=lambda new: agent30.save(file, new))
    assert agent30.load(file) == state and not agent30.run(simple30.DAYS[-1], agent30.load(file))


def test_30_nobody_sees_the_future():
    assert all(notice["listed"] <= "2026-11-13T09:00" for notice in simple30.listed(simple30.DAYS[12]))
