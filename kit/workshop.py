"""Run tests for code that a model wrote. Everything happens in the locked sandbox of agent 9, and no file is written."""
import importlib.util
import json
from pathlib import Path

_file = Path(__file__).parent.parent / "agents/09_code_mode/sandbox.py"
_spec = importlib.util.spec_from_file_location("locked_sandbox", _file)
sandbox = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sandbox)

# This program runs inside the sandbox. The files of the shop exist only in its memory.
RUNNER = '''
import contextlib, importlib.abc, importlib.util, io, json, random, sys, traceback

files, lines = {}, set()

class Memory(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path=None, target=None):
        return importlib.util.spec_from_loader(name, self) if name in files else None
    def exec_module(self, module):
        exec(compile(files[module.__name__], module.__name__ + ".py", "exec"), module.__dict__)

sys.meta_path.insert(0, Memory())
code = {name + ".py" for name in records["files"]}

def watch(frame, event, _):
    name = frame.f_code.co_filename
    if name not in code:
        return None
    if event == "line" and frame.f_code.co_name != "<module>":
        lines.add(f"{name}:{frame.f_lineno}")
    return watch

def explain(error, source):
    last = [step for step in traceback.extract_tb(error.__traceback__) if step.filename == "test"]
    place = source.splitlines()[last[-1].lineno - 1].strip() if last else ""
    return f"{type(error).__name__}: {error} at: {place}"[:300]

def run(changes, cover=False, turn=0):  # every turn has its own random numbers, but always the same ones
    results, covered = {}, {}
    files.clear()
    files.update({**records["files"], **changes})
    for number, source in enumerate(records["tests"]):
        for name in list(sys.modules):
            if name in records["files"]:
                del sys.modules[name]
        space = {"__name__": "test"}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            random.seed(turn)
            try:
                exec(compile(source, "test", "exec"), space)
            except BaseException as error:
                results[f"{number}"] = explain(error, source)
                continue
            for name in [name for name in space if name.startswith("test") and callable(space[name])]:
                lines.clear()
                sys.settrace(watch if cover else None)
                try:
                    space[name]()
                    result = "ok"
                except BaseException as error:
                    result = explain(error, source)
                finally:
                    sys.settrace(None)
                results[f"{number}.{name}"] = result
                covered[f"{number}.{name}"] = sorted(lines)
    return results, covered

first, covered = run({}, True)
report = {"runs": [first], "bugs": []}
for turn in range(1, records["times"]):  # None means: the same as the first time. The report must stay short.
    again = run({}, turn=turn)[0]
    report["runs"].append(None if again == first else again)
for bug in records["bugs"]:  # only the numbers of the tests that notice the bug
    failed = {name: result for name, result in run(bug)[0].items() if result != "ok"}
    report["bugs"].append({name.split(".")[0]: result.split(":")[0] for name, result in failed.items()})
if records["cover"]:
    report["lines"] = covered
print(json.dumps(report))
'''


def run(files, tests, times=1, bugs=(), cover=False):
    """files: {name: code}. tests: a list of test files with functions test_...

    Return the results of every run. For every bug (changed files), return only the tests
    that failed, because they noticed it: {number of the test file: kind of error}."""
    job = {"files": files, "tests": list(tests), "times": times, "bugs": list(bugs), "cover": cover}
    try:
        report = json.loads(sandbox.run(RUNNER, job))
        return {**report, "runs": [run or report["runs"][0] for run in report["runs"]]}
    except (sandbox.SandboxError, json.JSONDecodeError) as error:
        broken = {"all": f"{type(error).__name__}: {error}"}
        return {"runs": [broken] * times, "bugs": [broken] * len(job["bugs"]), "lines": {}}


def problems(results):
    """The tests that did not pass, as text. No test at all is a problem, too."""
    if not results:
        return ["There is no test."]
    return [f"{name}: {result}" for name, result in results.items() if result != "ok"]


def read(folder):
    return {file.stem: file.read_text("utf-8") for file in sorted(Path(folder).glob("*.py"))}


def show(files):
    return "\n\n".join(f"=== {name}.py ===\n{code}" for name, code in files.items())
