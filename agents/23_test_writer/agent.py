"""Agent version: every test must earn its place. It must pass 5 times, and it must catch a bug that we planted."""
import ast
import copy

import simple
from kit import llm, workshop

TIMES = 5
MOST_BUGS = 40
EMPTY = {  # the break: these tests run a lot of code, but they check nothing
    "parcel": "import parcel\n\ndef test_all():\n    for g in (1, 5000, 20000, 90000):\n        parcel.price(g, 10, 10, 10)\n    parcel.pack([5, 5, 5], 10)\n",
    "vouchers": "import vouchers\n\ndef test_all():\n    vouchers.is_valid(vouchers.new_code())\n    vouchers.is_valid('?')\n    vouchers.winners([1, 2], 1)\n",
    "opening": "import opening\nfrom datetime import datetime\n\ndef test_all():\n    opening.is_open()\n    opening.next_opening(datetime(2026, 6, 7))\n    opening.hours_in_week()\n",
    "names": "import names\n\ndef test_all():\n    names.initials('mira van adler')\n    names.hide_mail('a@b')\n    names.hide_mail('')\n    names.short('x' * 50)\n",
}
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn,
        ast.NotIn: ast.In, ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.And: ast.Or, ast.Or: ast.And}


def plant_bugs(code):
    """Change one small thing in the code, again and again: < becomes <=, + becomes -, 10 becomes 11,
    min becomes max, and a call without values, such as .strip(), is gone."""
    bugs, tree = [], ast.parse(code)
    for place, node in enumerate(ast.walk(tree)):
        new = copy.deepcopy(tree)
        twin = list(ast.walk(new))[place]
        if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
            twin.ops[0] = SWAP[type(node.ops[0])]()
        elif isinstance(node, (ast.BinOp, ast.BoolOp)) and type(node.op) in SWAP:
            twin.op = SWAP[type(node.op)]()
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            twin.value += 1
        elif isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("min", "max"):
            twin.func.id = "max" if node.func.id == "min" else "min"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and not node.args and not node.keywords:
            twin.func, twin.args = ast.Name("(lambda value: value)", ast.Load()), [twin.func.value]
        else:
            continue
        bugs.append((node.lineno, ast.unparse(new)))
    return bugs[:MOST_BUGS]


def has_check(test):
    return any(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(test)))


def judge(name, tests, bugs, first, log):
    """Return the tests that may stay, and the places of the bugs that they catch."""
    report = workshop.run({name: simple.OLD[name]}, tests, TIMES, [{name: code} for _, code in bugs], cover=True)
    if "all" in report["runs"][0]:  # nothing ran, so no test can prove anything
        log(f"OUT   all tests: {report['runs'][0]['all']}")
        return [], set()
    kept, caught, seen = [], set(), set()
    for number, test in enumerate(tests):
        mine = lambda results: {key: value for key, value in results.items() if key.split(".")[0] == str(number)}
        lines = {line for key, found in mine(report["lines"]).items() for line in found}
        if any(workshop.problems(mine(run)) for run in report["runs"]):
            reason = "OUT   does not pass 5 times"
        else:
            hits = {place for place, run in enumerate(report["bugs"]) if str(number) in run}
            # The fix: no check, no place. Before, a test could stay because it ran new lines, or because a bug crashed it.
            if hits and has_check(test) or first and (hits or lines - seen):
                reason = f"stays catches {len(hits)} planted bugs" + (f", runs {len(lines - seen)} new lines" if first else "")
                kept.append(test)
                caught |= hits
                seen |= lines
            else:
                reason = "OUT   catches no planted bug" if has_check(test) else "OUT   has no check inside"
        title = next((line for line in test.splitlines() if line.startswith("def test")), "no test")
        log(f"{reason:<48}{title}")
    return kept, caught


def write(name, empty=False, first=False, log=lambda *_: None):
    """Return the tests that stay and the model answers."""
    tests, answers = simple.write(name)
    bugs = plant_bugs(simple.OLD[name])
    kept, caught = judge(name, tests + ([EMPTY[name]] if empty else []), bugs, first, log)
    log(f"{len(caught)} of {len(bugs)} planted bugs are caught.\n")
    if len(caught) == len(bugs):
        return kept, answers
    code = simple.OLD[name].splitlines()
    places = sorted({line for place, (line, _) in enumerate(bugs) if place not in caught})
    missing = "\n".join(f"line {line}: {code[line - 1].strip()}" for line in places)
    answer = llm.ask(simple.SYSTEM, f"=== {name}.py ===\n{simple.OLD[name]}\n\nThere are tests already, but they do not notice "
                                    f"small mistakes in these lines. Write tests that do:\n{missing}", simple.SCHEMA, 8000)
    more, _ = judge(name, answer.data["tests"], bugs, first, log)
    return kept + more, answers + [answer]


if __name__ == "__main__":
    simple.main(write)
