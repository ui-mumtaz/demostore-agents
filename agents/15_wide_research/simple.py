"""Simple version: one prompt reads all supplier pages and fills the whole table."""
import sys

from kit import cases, llm

# The model often left a column with the name "minimum" empty. With a clear name, it fills it.
ORDER = "minimum" if "--first" in sys.argv else "smallest_order"
RULES = f"""Copy the facts from the page of the supplier. Use null if the page does not say it. Never guess.
city: where the goods come from now. price: euros for one normal piece now. {ORDER}: pieces in the smallest order.
delivery_days: for a normal order. payment_days: days to pay an invoice. warranty_months: for new goods.
certificate: the one they have now, for example ISO 9001. return_days: days to send goods back."""
TEXT, NUMBER = {"type": ["string", "null"]}, {"type": ["number", "null"]}
CELLS = {"city": TEXT, "price": NUMBER, ORDER: NUMBER, "delivery_days": NUMBER, "payment_days": NUMBER,
         "warranty_months": NUMBER, "certificate": TEXT, "return_days": NUMBER}
ROW = {"type": "object", "properties": CELLS, "required": list(CELLS), "additionalProperties": False}
SCHEMA = {
    "type": "object",
    "properties": {"rows": {"type": "array", "items": {
        "type": "object", "properties": {"name": {"type": "string"}, **CELLS},
        "required": ["name", *CELLS], "additionalProperties": False}}},
    "required": ["rows"],
    "additionalProperties": False,
}


def research(names, pages, effort="low"):
    """Return the table {name: row} and the model answers."""
    text = "\n\n".join(pages.values())
    answer = llm.ask(f"You compare suppliers for DemoStore. Return one row for every supplier in the list.\n{RULES}",
                     f"SUPPLIERS\n{', '.join(names)}\n\nPAGES\n{text}", SCHEMA, 16_000, effort=effort, unfinished_ok=True)
    rows = answer.data["rows"] if answer.data else []
    return {row.pop("name"): row for row in [dict(row) for row in rows]}, [answer]


def show(table, names):
    print(f"{'':<17}" + "".join(f"{cell[:10]:>12}" for cell in CELLS))
    for name in names:
        row = table.get(name) or {}
        print(f"{name:<17}" + "".join(f"{str(row.get(cell) if row.get(cell) is not None else '-'):>12}" for cell in CELLS)
              + ("   NO PAGE" if row.get("missing") else ""))


def main(research):
    data = cases.load(__file__)
    names = [supplier["name"] for supplier in data]
    pages = {supplier["name"]: supplier["page"] for supplier in data}
    if "--remove" in sys.argv:
        del pages[sys.argv[sys.argv.index("--remove") + 1]]
    show(research(names, pages)[0], names)


if __name__ == "__main__":
    main(research)
