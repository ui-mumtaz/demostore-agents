"""Is a new file really in the new style, and does it still do the same? Reading the code runs nothing. Calls run in the sandbox."""
import ast
import json
import re
from pathlib import Path

from kit import cases, workshop

HERE = Path(__file__).parent
OLD = workshop.read(HERE / "old")
CALLS = {case["file"]: case["calls"] for case in cases.load(__file__)}
STYLE = """1. Function and variable names use small letters and underscores: makeLabel becomes make_label. No other new names.
2. Every parameter and every return value has a type hint.
3. Every function has a docstring.
4. Texts are built with f-strings: no % and no .format().
5. Compare with None by "is" or "is not", and never compare with True or False.
6. No bare except: name the errors that can really happen.
7. Every function must return exactly the same values as before."""


def snake(name):
    return re.sub(r"([A-Z])", lambda letter: "_" + letter[1].lower(), name)


def style_problems(code):
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return [f"The file is not complete: {error.msg}"]
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            args = node.args.args + node.args.kwonlyargs
            if node.name != node.name.lower() or any(arg.arg != arg.arg.lower() for arg in args):
                found.append(f"{node.name}: a name has capital letters")
            if node.returns is None or any(arg.annotation is None for arg in args):
                found.append(f"{node.name}: a type hint is missing")
            if not ast.get_docstring(node):
                found.append(f"{node.name}: the docstring is missing")
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod) and isinstance(node.left, (ast.Constant, ast.JoinedStr)):
            found.append(f"line {node.lineno}: a text with %")
        elif isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "format":
            found.append(f"line {node.lineno}: a text with .format()")
        elif isinstance(node, ast.Compare) and any(isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant)
                                                   and (right.value is None or isinstance(right.value, bool))
                                                   for op, right in zip(node.ops, node.comparators)):
            found.append(f"line {node.lineno}: a comparison with == None, True or False")
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            found.append(f"line {node.lineno}: a bare except")
    return found


def problems(name, code):
    """All problems of one new file. An empty list means: moved."""
    found = style_problems(code)
    if found:
        return found
    lines = ["import json", "import old, new", "", "def test_same():"]
    for function, args in CALLS[name]:
        text = f"json.loads({json.dumps(json.dumps(args))})"
        lines += [f"    a, b = old.{function}(*{text}), new.{snake(function)}(*{text})",
                  f"    assert a == b and type(a) is type(b), {json.dumps(snake(function))} + f': before {{a!r}}, now {{b!r}}'"]
    return workshop.problems(workshop.run({"old": OLD[name], "new": code}, ["\n".join(lines)])["runs"][0])
