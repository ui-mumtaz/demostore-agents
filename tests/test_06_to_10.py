import json
import sqlite3
import subprocess
import sys

import pytest

from conftest import use
from kit import cases, llm
from kit.llm import Answer

simple6, agent6, _ = use("06_tool_layer")
simple7, agent7, run7 = use("07_text_to_sql")
simple8, agent8, _ = use("08_tool_search")
simple9, agent9, run9 = use("09_code_mode")
simple10, agent10, run10 = use("10_solver_agent")
store, shop, sandbox, network = agent6.store, agent7.shop, agent9.sandbox, agent10.network


def fake(monkeypatch, *replies):
    """The fake model gives these replies one after another, and repeats the last one."""
    left, calls = list(replies), []

    def ask(system, user, schema, *_, **__):
        calls.append(user)
        return Answer(left.pop(0) if len(left) > 1 else left[0], 10, 10, 1.0, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    return calls


# ---------- 6: tool layer ----------

ALL6 = cases.load(agent6.__file__) + cases.load(agent6.__file__, "pushy_customers.jsonl")


@pytest.mark.parametrize("case", ALL6, ids=lambda case: case["about"])
def test_every_allowed_change_passes_the_tool_layer(case):
    if case["change"]:
        assert store.change(case["customer"], *case["change"][:2]) == case["change"]


def test_no_model_answer_can_make_a_forbidden_change():
    """Try every action on every order for every customer. Only confirmed and allowed ones may pass."""
    passed = set()
    for customer in {order["customer"] for order in store.ORDERS.values()}:
        for number, order in store.ORDERS.items():
            for action in ("cancel", "refund", "none", "delete"):
                try:
                    done = store.change(customer, action, number)
                except store.Refused:
                    continue
                assert order["customer"] == customer and order["confirmed"] == action
                assert order["status"] == {"cancel": "open", "refund": "returned"}[action]
                assert done[2] <= 200 or order["manager_approved"]
                passed.add((action, number))
    assert len(passed) == 11  # 10 in the test cases, and D-1022, where the customer only asks


def test_the_model_never_sees_other_customers(monkeypatch):
    calls = fake(monkeypatch, {"action": "refund", "order": "D-1004"})
    result, _, reason = agent6.decide("mira", "Refund D-1004")
    assert result is None and "does not belong" in reason
    assert "D-1001" in calls[0] and '"D-1004"' not in calls[0]


# ---------- 7: text to SQL ----------

@pytest.mark.parametrize("sql", ["DELETE FROM orders", "UPDATE orders SET status='X'", "DROP TABLE orders",
                                 "PRAGMA table_info(orders)", "ATTACH 'other.db' AS other", "SELECT 1; DELETE FROM orders"])
def test_the_database_can_only_be_read(sql):
    with pytest.raises((sqlite3.Error, sqlite3.Warning)):
        shop.run(sql)
    assert shop.run("SELECT COUNT(*) FROM orders") == [[600]]


def test_an_endless_query_is_stopped():
    with pytest.raises(sqlite3.Error):
        shop.run("SELECT COUNT(*) FROM order_lines a, order_lines b, order_lines c, order_lines d")


def test_sql_agent_looks_corrects_and_answers(monkeypatch):
    step = lambda action, sql="", table="", column="": {"action": action, "table": table, "column": column, "sql": sql}
    calls = fake(monkeypatch, step("query", "SELECT nothing FROM orders"), step("values", table="orders", column="status"),
                 step("query", "SELECT COUNT(*) FROM orders WHERE status='CXL'"), step("done"))
    rows, answers, _ = agent7.solve("How many?")
    assert rows == [[42]] and len(answers) == 4
    assert "ERROR" in calls[1] and "CXL" in calls[2]


def test_sql_agent_has_a_step_limit(monkeypatch):
    calls = fake(monkeypatch, {"action": "query", "table": "", "column": "", "sql": "SELECT 1"})
    agent7.solve("How many?")
    assert len(calls) == agent7.STEPS


def test_comparing_rows():
    assert run7.same([["a", 1.004]], [[1, "a"]]) and not run7.same([[1]], [[2]]) and not run7.same(None, [[1]])


# ---------- 8: tool search ----------

def test_200_different_tools():
    definitions = agent8.tools.TOOLS
    assert len(definitions) == 200 and all(name == tool["name"] for name, tool in definitions.items())


def test_search_finds_the_plain_words():
    assert "cancel_meeting" in agent8.search("Cancel the meeting number 55.")


def test_only_the_picked_definitions_are_loaded(monkeypatch):
    calls = fake(monkeypatch, {"names": ["create_employee", "invented_tool", "find_employee"]}, {"tool": "create_employee"})
    tool, answers = agent8.choose("Add Jana to our staff")
    assert tool == "create_employee" and len(answers) == 2
    assert calls[1].count('"description": ') > 2 and "invented_tool" not in calls[1] and "create_order" not in calls[1]


def test_first_version_needs_one_call(monkeypatch):
    calls = fake(monkeypatch, {"tool": "cancel_meeting"})
    assert agent8.choose("Cancel the meeting 55", first=True)[0] == "cancel_meeting" and len(calls) == 1


# ---------- 9: code mode ----------

def test_locks_are_on():
    locks = " ".join(sandbox.LOCKS)
    for lock in ("--network none", "--read-only", "--cap-drop ALL", "--memory 256m", "--pids-limit", "no-new-privileges"):
        assert lock in locks


def test_failed_program_is_written_again(monkeypatch):
    results = iter([sandbox.SandboxError("NameError: x"), "126"])

    def run(program, rows):
        result = next(results)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(sandbox, "run", run)
    calls = fake(monkeypatch, {"program": "print(x)"}, {"program": "print(126)"})
    result, answers = agent9.solve("How many?")
    assert result == "126" and len(answers) == 2 and "NameError" in calls[1]


REAL_POPEN = subprocess.Popen


def pretend_docker(monkeypatch, code, seconds=2, dot="print('.', end='', flush=True)\n"):
    """Start a harmless local program in place of the container, to test the limits around it."""
    monkeypatch.setattr(sandbox, "SECONDS", seconds)
    monkeypatch.setattr(sandbox.subprocess, "run", lambda *_, **__: None)
    monkeypatch.setattr(sandbox.subprocess, "Popen", lambda command, **more: REAL_POPEN([sys.executable, "-c", dot + code], **more))


def test_sandbox_time_limit(monkeypatch):
    pretend_docker(monkeypatch, "while True: pass", seconds=1)
    with pytest.raises(sandbox.SandboxError, match="after 1 seconds"):
        sandbox.run("", [])


def test_slow_start_of_docker_is_not_the_fault_of_the_program(monkeypatch):
    pretend_docker(monkeypatch, "print('.', end='', flush=True); print(7)", seconds=1, dot="import time; time.sleep(1.5)\n")
    assert sandbox.run("", []) == "7"


def test_docker_that_does_not_run(monkeypatch):
    pretend_docker(monkeypatch, "import sys; sys.exit(1)", dot="")
    with pytest.raises(sandbox.DockerError, match="Is Docker running"):
        sandbox.run("", [])


def test_sandbox_output_limit(monkeypatch):
    pretend_docker(monkeypatch, "while True: print('x' * 1000)", seconds=20)
    with pytest.raises(sandbox.SandboxError, match="too much output"):
        sandbox.run("", [])


def test_sandbox_shows_the_error_and_the_result(monkeypatch):
    pretend_docker(monkeypatch, "import sys; sys.stdin.read(); 1/0")
    with pytest.raises(sandbox.SandboxError, match="ZeroDivisionError"):
        sandbox.run("", [])
    pretend_docker(monkeypatch, "import sys, json; print(json.load(sys.stdin)['records'][0])")
    assert sandbox.run("", [7]) == "7"


def test_comparing_answers():
    assert run9.same("P-2, P-1", "P-1, P-2") and run9.same("€16,336.320", "16336.32") and run9.same("2.50 euros", "2.5") and not run9.same("125", "126")


# ---------- 10: solver ----------

CASES10 = cases.load(agent10.__file__)


@pytest.mark.parametrize("case", CASES10, ids=lambda case: case["question"][:40])
def test_solver_plans_are_allowed(case):
    plan, cost = network.solve(case["change"])
    if plan is not None:
        assert not network.problems(plan, case["change"]) and network.price(plan, case["change"]) == pytest.approx(cost, abs=0.02)
    assert run10.judge(plan, case["change"]) == "ok"


def test_judge_finds_bad_plans():
    plan, _ = network.solve()
    some = next(iter(plan))
    assert run10.judge({**plan, some: plan[some] + 5}, network.NOTHING) == "NOT ALLOWED"
    assert run10.judge(None, network.NOTHING) == "WRONG: no plan"
    assert "too much" in run10.judge(network.solve({**network.NOTHING, "blocked": [
        {"warehouse": some[0], "region": some[1]}]})[0], network.NOTHING)


def test_every_schema_is_closed():
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node["additionalProperties"] is False and set(node["required"]) == set(node["properties"])
            for value in node.values():
                walk(value)

    for module in (simple6, agent6, simple7, agent7, simple8, simple9, agent9, simple10, agent10):
        walk(json.loads(json.dumps(module.SCHEMA)))
    walk(agent8.CATALOG_SCHEMA)
