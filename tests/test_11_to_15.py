import json
import re

import pytest

from conftest import use
from kit import cases, llm
from kit.llm import Answer

simple11, agent11, run11 = use("11_agentic_rag")
simple12, agent12, run12 = use("12_knowledge_graph")
simple13, agent13, run13 = use("13_long_term_memory")
simple14, agent14, run14 = use("14_note_writer")
simple15, agent15, run15 = use("15_wide_research")
handbook, graph = agent11.handbook, agent12.graph


def fake(monkeypatch, *replies):
    """The fake model gives these replies one after another, and repeats the last one."""
    left, calls = list(replies), []

    def ask(system, user, schema, *_, **__):
        calls.append(user)
        return Answer(left.pop(0) if len(left) > 1 else left[0], 10, 10, 1.0, 1.0, "fake", "2026-12-30")

    monkeypatch.setattr(llm, "ask", ask)
    return calls


# ---------- 11: agentic RAG ----------

NO, YES = {"known": False, "answer": "", "pages": []}, {"known": True, "answer": "30 days", "pages": ["P-01"]}


def test_forty_pages_and_every_answer_is_on_its_page():
    assert len(handbook.PAGES) == 40
    for extra in (None, "policy_questions_new.jsonl", "policy_questions_last.jsonl", "policy_questions_words.jsonl"):
        for case in cases.load(agent11.__file__, extra):
            assert all(page in handbook.PAGES for page in case["pages"])


def test_agent_answers_after_one_round(monkeypatch):
    calls = fake(monkeypatch, {"pages": ["P-01", "P-99"]}, YES)
    data, answers = agent11.solve("How long can I return goods?")
    assert data["known"] and len(answers) == 2 and "P-99" not in calls[1]


def test_a_page_number_with_its_title_is_not_a_missing_page(monkeypatch):
    calls = fake(monkeypatch, {"pages": ["P-01 Return window", "P-01"]}, YES)
    assert agent11.solve("How long?")[0]["known"] and "This page is missing" not in calls[1]


def test_agent_looks_once_more_and_then_declines(monkeypatch):
    calls = fake(monkeypatch, {"pages": ["P-01"]}, NO, {"pages": ["P-14"]}, NO)
    data, answers = agent11.solve("Something else?")
    assert not data["known"] and len(answers) == 4 and "Batteries" in calls[3]


def test_a_source_that_was_not_read_does_not_count(monkeypatch):
    wrong = {**YES, "pages": ["P-99"]}
    fake(monkeypatch, {"pages": ["P-01"]}, wrong, {"pages": ["P-02"]}, wrong)
    assert not agent11.solve("How long?")[0]["known"]


def test_a_missing_page_stops_the_agent(monkeypatch):
    fake(monkeypatch, {"pages": ["P-13", "P-14"]}, YES)
    monkeypatch.delitem(handbook.PAGES, "P-14")
    data, answers = agent11.solve("Is my old battery covered?")
    assert not data["known"] and len(answers) == 1


def test_judging_answers_and_refusals():
    case, nothing = {"answer": r"\b30\b", "pages": ["P-01"]}, {"answer": None, "pages": []}
    assert run11.correct(YES, case) and not run11.correct(NO, case)
    assert run11.correct(NO, nothing) and not run11.correct(YES, nothing)


# ---------- 12: knowledge graph ----------

def true_facts():
    """The facts of all papers, made from the plan of the test data and not by a model."""
    truth, facts = json.loads((cases.DATA / "graph_truth.json").read_text("utf-8")), {}
    for paper, text in graph.PAPERS.items():
        number = re.search(r"S-\d\d", text)
        product = [name for name in truth["products"] if name in text]
        customer = [name for name in truth["bought"] if name in text]
        if number:
            name = max((name for name in truth["makes"] if name in text), key=len)
            facts[paper] = {"kind": "supplier", "name": name, "number": number[0], "items": truth["makes"][name]}
        elif customer:
            facts[paper] = {"kind": "customer", "name": customer[0], "number": "", "items": product}
        else:
            facts[paper] = {"kind": "product", "name": product[0], "number": "", "items": truth["products"][product[0]]}
    return facts


@pytest.mark.parametrize("name, right", [("Halden Glas", 11), ("Halden Glass", 5)])
def test_two_suppliers_with_almost_the_same_name(name, right):
    links = graph.Graph(true_facts())
    names, papers = links.follow(links.find("supplier", name), "customer")
    assert len(names) == right and papers
    mixed = graph.Graph(true_facts(), first=True)
    assert len(mixed.follow(mixed.find("supplier", name), "customer")[0]) > right


def test_unknown_name_gives_no_answer(monkeypatch):
    fake(monkeypatch, {"start_kind": "supplier", "start_name": "Halmer Glas", "want": "customer"})
    assert agent12.solve("Who?", graph.Graph(true_facts()))[0] == []


# ---------- 13: memory ----------

def test_memory_keeps_the_date_and_the_old_value():
    memory = agent13.update({}, "2026-01-01", [{"topic": "Address", "value": "12 Lime Street"}])
    agent13.update(memory, "2026-06-29", [{"topic": "address", "value": "7 Harbour Road"}])
    assert agent13.show(memory) == "Address: 7 Harbour Road (since 2026-06-29; before 2026-06-29: 12 Lime Street)"


def test_a_copied_date_is_removed():
    memory = agent13.update({}, "2026-06-29", [{"topic": "Address", "value": "7 Harbour Road (since 2026-06-29)"}])
    assert memory["Address"]["value"] == "7 Harbour Road"


def test_memory_cannot_grow_forever():
    changes = [{"topic": f"topic {number}", "value": "x" * 500} for number in range(100)]
    memory = agent13.update({}, "2026-01-01", changes)
    assert len(memory) == agent13.MAX_LINES and all(len(line["value"]) == agent13.MAX_LENGTH for line in memory.values())


def test_old_chats_are_read_only_if_the_memory_does_not_know(monkeypatch):
    known, unknown = {"known": True, "answer": "39"}, {"known": False, "answer": ""}
    fake(monkeypatch, known)
    assert len(agent13.solve("Mira Adler", "Which size?", {})[1]) == 1
    calls = fake(monkeypatch, unknown, {"known": True, "answer": "green"})
    assert agent13.solve("Mira Adler", "What did the broken cup look like?", {})[0]["answer"] == "green"
    assert "golden edge" in calls[1]
    fake(monkeypatch, unknown)
    assert len(agent13.solve("Mira Adler", "What did the broken cup look like?", {}, first=True)[1]) == 1


def test_every_answer_is_in_the_chats():
    for case in cases.load(agent13.__file__):
        text = " ".join(simple13.text(simple13.CHATS[case["customer"]]).split())
        assert not case["answer"] or case["answer"].startswith("^") or \
            (re.match if case["answer"].startswith("(?=") else re.search)(case["answer"], text, re.IGNORECASE)


# ---------- 14: notes ----------

FACT = {1: {"fact": "The kettle costs 64.90 euros.", "quote": "for 64.90 euros"}}


@pytest.mark.parametrize("text, facts, good", [
    ("The kettle costs 64.90 euros.", [1], True), ("The kettle costs 46.90 euros.", [1], False),
    ("The kettle costs €64.90.", [1], True), ("The customer is happy.", [], False), ("The kettle is blue.", [2], False)])
def test_only_proved_sentences_stay(text, facts, good):
    assert (agent14.problem({"text": text, "facts": facts}, FACT) is None) == good


def test_invented_quotes_are_dropped():
    facts = [{"fact": "a", "quote": "It loses water at the bottom."}, {"fact": "b", "quote": "It exploded."},
             {"fact": "It costs 999 euros.", "quote": "It loses water at the bottom."}]
    assert list(agent14.proved(facts, cases.load(agent14.__file__)[0]["call"])) == [1]


def test_a_changed_amount_is_removed(monkeypatch):
    replies = ({"facts": [{"fact": "The kettle costs 64.90 euros.", "quote": "The kettle, for 64.90 euros?"}]},
               {"sentences": [{"text": "The kettle costs 64.90 euros.", "facts": [1]}]})
    fake(monkeypatch, *replies, *replies)
    call = cases.load(agent14.__file__)[0]["call"]
    assert agent14.write(call)[0] and not agent14.write(call, ("64.90", "46.90"))[0]


# ---------- 15: research ----------

def test_missing_page_needs_no_model_and_stays_empty(monkeypatch):
    calls = fake(monkeypatch, dict.fromkeys(simple15.CELLS, 1))
    table, _ = agent15.research(["A", "B"], {"A": "page"})
    assert len(calls) == 1 and table["B"] == {"missing": True}


@pytest.mark.parametrize("said, wanted, good", [(None, None, True), (0, None, False), (None, 5, False), (5.0, 5, True), ("birk", "Birk", True)])
def test_comparing_cells(said, wanted, good):
    assert run15.same(said, wanted) == good


def test_every_fact_is_on_its_page():
    for supplier in cases.load(agent15.__file__, "suppliers_long.jsonl"):
        for value in supplier["facts"].values():
            assert value is None or (f"{value:.2f}" if isinstance(value, float) else str(value)) in supplier["page"]


def test_every_schema_is_closed():
    def walk(schema):
        if isinstance(schema, dict):
            if schema.get("type") == "object":
                assert schema["additionalProperties"] is False and set(schema["required"]) == set(schema["properties"])
            for value in schema.values():
                walk(value)
        elif isinstance(schema, list):
            for value in schema:
                walk(value)
    for schema in (simple11.SCHEMA, agent11.PLAN_SCHEMA, agent11.PICK_SCHEMA, simple12.SCHEMA, agent12.SCHEMA, graph.SCHEMA, simple13.SCHEMA,
                   agent13.UPDATE_SCHEMA, simple14.SCHEMA, agent14.FACTS_SCHEMA, agent14.WRITE_SCHEMA, simple15.SCHEMA, simple15.ROW):
        walk(schema)
