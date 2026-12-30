import subprocess

import pytest

from conftest import use
from kit import cases, llm, workshop
from kit.llm import Answer

simple21, agent21, run21 = use("21_bug_fixer")
simple22, agent22, run22 = use("22_code_review")
simple23, agent23, run23 = use("23_test_writer")
simple24, agent24, run24 = use("24_migration")
simple25, agent25, run25 = use("25_form_repair")
check, supplier_page = simple24.check, simple25.supplier_page


def docker_runs():
    try:
        return subprocess.run(["docker", "image", "inspect", workshop.sandbox.IMAGE], capture_output=True, timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


docker = pytest.mark.skipif(not docker_runs(), reason="Docker or its Python image is not there")


def fake(monkeypatch, *replies):
    """The fake model gives these replies one after another, and repeats the last one."""
    left, calls = list(replies), []

    def ask(system, user, schema, *_, **__):
        calls.append(f"{system}\n{user}")
        return Answer(left.pop(0) if len(left) > 1 else left[0], 10, 10, 1.0, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    return calls


# ---------- the workshop ----------

GOOD, BAD = {"a": "def f(x):\n    return x + 1\n"}, {"a": "def f(x):\n    return x - 1\n"}
TEST = "from a import f\ndef test_f():\n    assert f(1) == 2\n"


@docker
def test_workshop_runs_tests_finds_bugs_and_sees_lines():
    report = workshop.run(GOOD, [TEST], 3, [BAD], cover=True)
    assert [workshop.problems(run) for run in report["runs"]] == [[], [], []]
    assert report["bugs"] == [{"0": "AssertionError"}]
    assert report["lines"] == {"0.test_f": ["a.py:2"]}


@docker
def test_workshop_reports_every_kind_of_failure():
    for test in ("def test_a(:", "import nothing_there", "def test_a():\n    raise SystemExit", "x = 1"):
        assert workshop.problems(workshop.run(GOOD, [test])["runs"][0])


@docker
def test_workshop_has_no_internet():
    test = "import urllib.request\ndef test_a():\n    urllib.request.urlopen('http://example.com', timeout=3)\n"
    assert "URLError" in workshop.problems(workshop.run(GOOD, [test])["runs"][0])[0]


@docker
def test_workshop_uses_other_random_numbers_in_every_turn_but_repeats_itself():
    test = "import random\ndef test_a():\n    assert False, random.random()\n"
    first, again = (workshop.run(GOOD, [test], 5)["runs"] for _ in range(2))
    assert first == again and len({run["0.test_a"] for run in first}) == 5


def test_workshop_counts_a_broken_sandbox_as_a_problem(monkeypatch):
    def broken(*_):
        raise workshop.sandbox.SandboxError("too long")
    monkeypatch.setattr(workshop.sandbox, "run", broken)
    report = workshop.run(GOOD, [TEST], 2, [BAD])
    assert all(workshop.problems(run) for run in report["runs"])


# ---------- 21: bug fixer ----------

@docker
def test_21_every_bug_is_hidden_from_the_old_tests_and_seen_by_the_final_check():
    def look(case):
        run = workshop.run(simple21.broken_shop(case), [simple21.OLD_TESTS, simple21.HIDDEN_TESTS])["runs"][0]
        return {line[0] for line in workshop.problems(run)}
    assert cases.each(look, cases.load(simple21.__file__), 4) == [{"1"}] * 12
    assert not workshop.problems(workshop.run(simple21.SHOP, [simple21.OLD_TESTS, simple21.HIDDEN_TESTS])["runs"][0])


def results(monkeypatch, *problems):
    """The fake workshop gives these results one after another."""
    left = list(problems)
    monkeypatch.setattr(workshop, "run", lambda *_, **__: {"runs": [{"0.test_a": left.pop(0)}], "bugs": [], "lines": {}})


FIX = {"files": [{"name": "money", "code": "new"}]}


def test_21_the_test_must_fail_before_the_fix(monkeypatch):
    calls = fake(monkeypatch, {"test": "t1"}, {"test": "t2"}, FIX)
    results(monkeypatch, "ok", "AssertionError: at: x", "ok")
    files, answers = agent21.fix("wrong", dict(simple21.SHOP))
    assert files["money"] == "new" and len(answers) == 3 and "It passes" in calls[1]


def test_21_no_proof_or_red_tests_change_nothing(monkeypatch):
    fake(monkeypatch, {"test": "t"})
    results(monkeypatch, "ok", "ok", "ok")
    assert agent21.fix("wrong", simple21.SHOP)[0] == simple21.SHOP
    fake(monkeypatch, {"test": "t"}, FIX)
    results(monkeypatch, "AssertionError: at: x", *["AssertionError: at: x"] * 3)
    files, answers = agent21.fix("wrong", simple21.SHOP)
    assert files == simple21.SHOP and len(answers) == 4


def test_21_no_version_sees_the_hidden_tests(monkeypatch):
    calls = fake(monkeypatch, {"test": "t"}, FIX)
    results(monkeypatch, "AssertionError: at: x", "ok")
    agent21.fix("wrong", simple21.SHOP)
    assert not any("The final check" in call for call in calls)


# ---------- 22: code review ----------

CLAIM = {"function": "euros", "problem": "wrong"}


def test_22_data_and_changes_fit():
    data = cases.load(simple22.__file__)
    assert sum(bool(case["bug"]) for case in data) == 9 and len(data) == 16
    assert all(bool(case["bug"]) == bool(case["functions"]) and simple22.difference(*simple22.versions(case)) for case in data)


@pytest.mark.parametrize("before, after, kept", [("ok", "AssertionError: x", 1), ("ok", "ok", 0), ("AssertionError: x", "AssertionError: x", 0)])
def test_22_a_claim_needs_a_test_that_only_fails_on_the_new_code(monkeypatch, before, after, kept):
    fake(monkeypatch, *[{"claims": [CLAIM]}] * 3, {"test": "t"})
    results(monkeypatch, before, after)
    claims, answers = agent22.review(cases.load(simple22.__file__)[13])
    assert len(claims) == kept and len(answers) == 4


def test_22_no_test_means_no_claim_and_the_model_never_sees_the_solution(monkeypatch):
    calls = fake(monkeypatch, *[{"claims": [CLAIM]}] * 3, {"test": ""})
    case = cases.load(simple22.__file__)[13]
    assert agent22.review(case)[0] == [] and not any(case["bug"] in call for call in calls)


# ---------- 23: test writer ----------

@docker
def test_23_a_test_must_pass_and_catch_a_bug():
    right = "import names\ndef test_a():\n    assert names.short('x' * 20) == 'x' * 20\n"
    wrong = "import names\ndef test_a():\n    assert names.short('x') == 'y'\n"
    luck = "import names, random\ndef test_a():\n    assert names.short('x' * 20) == 'x' * 20 and random.random() < 0.01\n"
    bugs = agent23.plant_bugs(simple23.OLD["names"])
    tests = [right, wrong, luck, agent23.EMPTY["names"]]
    kept, caught = agent23.judge("names", tests, bugs, False, lambda *_: None)
    assert kept == [right] and caught
    assert agent23.EMPTY["names"] in agent23.judge("names", tests, bugs, True, lambda *_: None)[0]


@docker
def test_23_no_test_catches_nothing_and_a_long_report_fits():
    bugs = [{"opening": code} for _, code in agent23.plant_bugs(simple23.OLD["opening"])]
    assert workshop.run({"opening": simple23.OLD["opening"]}, [], 1, bugs)["bugs"] == [{}] * len(bugs)
    test = "import opening\ndef test_a_very_long_name_for_a_test_that_checks_the_hours_of_one_week():\n    assert opening.hours_in_week() == 49\n"
    report = workshop.run({"opening": simple23.OLD["opening"]}, [test] * 20, 5, bugs, cover=True)
    assert "all" not in report["runs"][0] and any(report["bugs"])


def test_23_planted_bugs_change_the_code():
    for code in simple23.OLD.values():
        bugs = agent23.plant_bugs(code)
        assert bugs and all(compile(bug, "bug", "exec") for _, bug in bugs) and len({bug for _, bug in bugs}) == len(bugs)


def test_23_hidden_bugs_fit():
    data = cases.load(simple23.__file__) + cases.load(simple23.__file__, "bugs_new.jsonl")
    assert len(data) == 36 and all(simple23.OLD[case["file"]].count(case["right"]) == 1 for case in data)


# ---------- 24: migration ----------

def test_24_every_old_file_breaks_the_style_and_every_function_is_checked():
    import ast
    for name, code in check.OLD.items():
        functions = {node.name for node in ast.parse(code).body}
        assert check.style_problems(code) and functions == {function for function, _ in check.CALLS[name]}


@pytest.mark.parametrize("code, word", [
    ('def f(a: int) -> str:\n    """D."""\n    return "%d" % a\n', "%"), ('def f(a: int) -> str:\n    """D."""\n    return "{}".format(a)\n', "format"),
    ('def f(a) -> int:\n    """D."""\n    return a\n', "hint"), ('def f(a: int) -> int:\n    return a\n', "docstring"),
    ('def fA(a: int) -> int:\n    """D."""\n    return a\n', "capital"), ('def f(a: int) -> bool:\n    """D."""\n    return a == None\n', "None"),
    ('def f(a: int) -> int:\n    """D."""\n    try:\n        return a\n    except:\n        return 0\n', "except"), ("def f(", "complete")])
def test_24_style_check_finds_each_rule(code, word):
    assert len(check.style_problems(code)) == 1 and word in check.style_problems(code)[0]


@pytest.mark.parametrize("first, moved", [(False, 3), (True, 2)])
def test_24_a_crash_loses_nothing_after_the_fix(monkeypatch, tmp_path, first, moved):
    fake(monkeypatch, {"code": "x = 1234567\n"})
    monkeypatch.setattr(check, "problems", lambda *_: [])
    agent24.migrate(["labels", "phone", "queue"], tmp_path, 1, first=first)
    answers = agent24.migrate(["labels", "phone", "queue"], tmp_path, first=first)
    assert sum(file.read_text() == "x = 1234567\n" for file in tmp_path.glob("*.py")) == moved and len(answers) == moved - 1


def test_24_the_simple_version_loses_everything(monkeypatch, tmp_path):
    fake(monkeypatch, {"code": "x = 1\n"})
    simple24.migrate(["labels", "phone"], tmp_path, 1)
    assert not list(tmp_path.glob("*"))


def test_24_a_red_file_is_never_saved(monkeypatch, tmp_path):
    calls = fake(monkeypatch, {"code": "x"})
    monkeypatch.setattr(check, "problems", lambda *_: ["still wrong"])
    agent24.migrate(["labels"], tmp_path)
    assert not list(tmp_path.glob("*")) and len(calls) == 3 and "still wrong" in calls[1]


# ---------- 25: form repair ----------

class Page:
    """A page without Chrome."""

    def __init__(self, version):
        self.fields = supplier_page.FIELDS[version]
        self.values, self.sent = {}, []

    def open(self, _):
        self.values = {}

    def run(self, script):
        if "querySelectorAll" in script:
            return [[find, label, kind] for find, label, kind, _ in self.fields]
        if ".click()" in script:
            meaning = {find: what for find, _, _, what in self.fields}
            self.sent.append({meaning[find]: value for find, value in self.values.items()})
        return "Thank you"


@pytest.fixture
def page(monkeypatch):
    def fill(browser, find, value):
        if find not in [field[0] for field in browser.fields]:
            return None
        browser.values[find] = value
        return value
    monkeypatch.setattr(simple25, "fill", fill)
    return Page


ORDERS = cases.load(simple25.__file__)


def test_25_no_model_on_the_old_page(monkeypatch, page):
    calls = fake(monkeypatch, {"find": ""})
    browser = page("old")
    script, _ = agent25.order(browser, "", ORDERS[0], simple25.RECORDED)
    assert browser.sent == [ORDERS[0]] and not calls and script == simple25.RECORDED


@pytest.mark.parametrize("version, repairs", [("renamed", ["person", "qty"]), ("moved", ["street2", "city2"])])
def test_25_repairs_are_saved(monkeypatch, page, version, repairs):
    calls = fake(monkeypatch, *[{"find": find} for find in repairs])
    browser, script = page(version), simple25.RECORDED
    for values in ORDERS[:3]:
        script, _ = agent25.order(browser, "", values, script)
    assert browser.sent == ORDERS[:3] and len(calls) == 2


@pytest.mark.parametrize("find", ["", "nothing", "mail", "company"])
def test_25_an_unsafe_repair_sends_nothing(monkeypatch, page, find):
    fake(monkeypatch, {"find": find})
    browser = page("renamed")
    with pytest.raises(simple25.StepError):
        agent25.order(browser, "", ORDERS[0], simple25.RECORDED)
    assert not browser.sent


def test_25_before_the_fix_the_order_goes_to_the_wrong_street(monkeypatch, page):
    fake(monkeypatch, {"find": ""})
    browser = page("moved")
    agent25.order(browser, "", ORDERS[0], simple25.RECORDED, first=True)
    assert "invoice_street" in browser.sent[0] and "street" not in browser.sent[0]
