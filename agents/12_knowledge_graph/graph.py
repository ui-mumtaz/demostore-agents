"""Facts as links, each with the paper it comes from. Following links is plain code, no model."""
import json
from difflib import SequenceMatcher
from pathlib import Path

from kit import cases, llm

PAPERS = json.loads(Path(__file__).with_name("papers.json").read_text("utf-8"))
STEPS = ["supplier", "part", "product", "customer"]  # supplier makes part, part is in product, customer has product

SYSTEM = """Read one paper of DemoStore and copy its facts. Do not add anything.
- kind supplier: a supplier makes parts. name = supplier, number = supplier number, items = the parts
- kind product: a product is built from parts. name = product, number = empty, items = the parts
- kind customer: a customer has a product. name = customer, number = empty, items = the products
Copy every name exactly as it is written, without words such as "one" or "the"."""

SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": ["supplier", "product", "customer"]},
        "name": {"type": "string"},
        "number": {"type": "string"},
        "items": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["kind", "name", "number", "items"],
    "additionalProperties": False,
}


def similar(one, two):
    return SequenceMatcher(None, one.casefold(), two.casefold()).ratio() > 0.85


def read_papers():
    """One model call for each paper. This happens once, not for every question."""
    return cases.each(lambda text: llm.ask(SYSTEM, text, SCHEMA), PAPERS.values())


class Graph:
    def __init__(self, facts, first=False):
        """facts: {paper: fact}. first: treat names that look almost the same as one name (before the fix)."""
        self.first, self.names, self.links = first, {}, []
        for paper, fact in facts.items():
            me = self.add(fact["kind"], fact["name"], fact["number"])
            for item in fact["items"]:
                other = self.add("product" if fact["kind"] == "customer" else "part", item)
                pair = (me, other) if fact["kind"] == "supplier" else (other, me)
                self.links.append((*pair, paper))

    def add(self, kind, name, number=""):
        """Return the identity of a thing. A supplier is its number, not its name."""
        known = self.find(kind, name)
        if known and not (number and not self.first and known != (kind, number)):
            return known
        key = (kind, name.casefold() if self.first or not number else number)
        self.names[key] = name
        return key

    def find(self, kind, name):
        for key, known in self.names.items():
            if key[0] == kind and (known.casefold() == name.casefold() or self.first and similar(known, name)):
                return key
        return None

    def follow(self, start, want, log=None):
        """Walk from one thing to all things of another kind. Return their names and the papers used."""
        here, papers = {start}, set()
        place, goal = STEPS.index(start[0]), STEPS.index(want)
        way = 1 if goal > place else -1
        while place != goal:
            place += way
            used = [link for link in self.links if link[0 if way == 1 else 1] in here
                    and link[1 if way == 1 else 0][0] == STEPS[place]]
            here = {link[1 if way == 1 else 0] for link in used}
            papers |= {link[2] for link in used}
            if log:
                log(f"  -> {STEPS[place]}: {', '.join(sorted(self.names[key] for key in here)) or 'nothing'}")
        return sorted(self.names[key] for key in here), sorted(papers)
