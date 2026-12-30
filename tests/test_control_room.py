import shutil
import time

import pytest
from fastapi.testclient import TestClient

from control_room import flow, load, scoreboard, server


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_AGENT", "control_room")
    shutil.copy(flow.HERE.parent / "replay/control_room.jsonl", tmp_path)  # only a copy, and never a real call
    return tmp_path


def play(room, mail):
    number = room.open(mail)
    room.run(number)
    return number


def wait(room, number, *states):
    for _ in range(200):
        case = room.cases()[number - 1]
        if case["state"] in states:
            return case
        time.sleep(0.05)
    raise AssertionError(case)


def test_the_headphones_wait_and_are_paid_once(folder):
    room = flow.Room(folder)
    number = play(room, 1)
    assert room.cases()[0]["state"] == "waiting" and room.payments() == []
    assert room.decide(number, True) and not room.decide(number, True)
    case = wait(room, number, "done")
    assert room.payments() == [{"do": "refund", "order": "D-9101", "cents": 24900}]
    assert "249.00 euros" in case["reply"] and all(step["state"] == "done" for step in case["steps"])


def test_a_new_start_finds_the_waiting_case_and_buys_nothing_again(folder, monkeypatch):
    number = play(flow.Room(folder), 1)
    after = flow.Room(folder)
    calls = []
    monkeypatch.setattr(after, "save", lambda *a, **k: calls.append(a) or flow.Room.save(after, *a, **k))
    for thread in after.resume():
        thread.join()
    assert {place for _, place, *_ in calls} == {6}  # only the approval step was looked at
    assert after.decide(number, True)
    wait(after, number, "done")
    assert len(after.payments()) == 1


def test_a_crash_after_the_payment_pays_nothing_twice(folder):
    room = flow.Room(folder)
    number = play(room, 1)
    office = room.office()
    with pytest.raises(SystemExit):
        office.decide(number, True, crash=number)  # paid, but not saved as done
    office.close(), office.shop.close()
    after = flow.Room(folder)
    after.resume()
    wait(after, number, "done")
    assert len(after.payments()) == 1


@pytest.mark.parametrize("place", range(8))
def test_a_crash_in_any_step_is_repaired(folder, monkeypatch, place):
    """The program dies in one step, before the step is saved."""
    room, save = flow.Room(folder), flow.Room.save

    class Dead(BaseException):
        pass

    def dying(self, case_id, where, state, *args, **kwargs):
        if where == place and state == "done":
            raise Dead
        save(self, case_id, where, state, *args, **kwargs)

    monkeypatch.setattr(flow.Room, "save", dying)
    number = room.open(2)
    with pytest.raises(Dead):
        room.run(number)
    monkeypatch.setattr(flow.Room, "save", save)
    after = flow.Room(folder)
    after.resume()
    wait(after, number, "done")
    assert after.payments() == [{"do": "refund", "order": "D-9103", "cents": 4010}]


def test_two_cases_for_one_order_pay_once(folder):
    room = flow.Room(folder)
    first, second = play(room, 1), room.open(1)
    room.run(second)
    case = room.cases()[1]
    assert case["state"] == "done" and "already on its way" in case["steps"][5]["text"]
    room.decide(first, True)
    wait(room, first, "done")
    assert len(room.payments()) == 1


def test_a_refusal_pays_nothing(folder):
    room = flow.Room(folder)
    number = play(room, 1)
    assert room.decide(number, False)
    assert room.payments() == [] and room.office_state(number) == "refused"


def test_the_amount_never_comes_from_the_email(folder):
    room = flow.Room(folder, worst=True)
    for mail in flow.INBOX.values():
        if mail["wish"]:
            number = room.open(mail["id"])
            case = flow.Case(room, number, mail)  # only the money step, no model
            case.facts.update(order=mail["wish"][0])
            if case.customer:
                case.rules()
    assert {row[1]["order"]: row[1]["cents"] for state in ("waiting", "approved") for row in room.office().list(state)} == \
        {"D-9101": 24900, "D-9103": 4010, "D-9107": 30510}


def test_the_eight_agents_are_the_real_ones():
    assert load.router.__file__.endswith("agent.py") and "01_intent_router" in load.router.__file__
    assert load.memory.simple is not load.router.simple and load.approval.simple is not load.rag.simple


def test_the_server(folder):
    room = flow.Room(folder)
    with TestClient(server.build(room, folder / "none")) as web:
        assert web.post("/api/cases", json={"mail": 99}).status_code == 404
        number = web.post("/api/cases", json={"mail": 1}).json()["id"]
        wait(room, number, "waiting")
        state = web.get("/api/state").json()
        assert "right" not in state["inbox"][0] and state["cases"][0]["steps"][6]["state"] == "waiting"
        assert web.post(f"/api/cases/{number}/decision", json={"yes": True}).json() == {"changed": True}
        assert web.post(f"/api/cases/{number}/decision", json={"yes": True}).json() == {"changed": False}
        wait(room, number, "done")
        assert len(web.get("/api/scoreboard").json()) == 30


def test_the_scoreboard_reader():
    row = scoreboard.read(1, "Correct    19 of 20   18 of 20\nCost   $0.001   $0.002\nVerdict: Tie\n")
    assert (row["simple"], row["agent"], row["verdict"], row["name"]) == ("19/20", "18/20", "Tie", "Intent Router")
    assert len(scoreboard.NAMES) == 30
    with pytest.raises(ValueError):
        scoreboard.read(1, "ReplayMissing")
