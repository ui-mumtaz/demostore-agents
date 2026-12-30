"""Agent version: one small worker for each supplier. Code joins the rows, and code marks a missing page."""
import simple
from kit import cases, llm

SYSTEM = f"You read the page of one supplier for DemoStore.\n{simple.RULES}"


def work(page):
    return llm.ask(SYSTEM, f"PAGE\n{page}", simple.ROW)


def research(names, pages):
    """Return the table {name: row} and the model answers."""
    there = [name for name in names if name in pages]
    answers = cases.each(lambda name: work(pages[name]), there, workers=12)
    table = {name: {"missing": True} for name in names}  # no page, no worker, no guess
    table.update({name: answer.data for name, answer in zip(there, answers)})
    return table, answers


if __name__ == "__main__":
    simple.main(research)
