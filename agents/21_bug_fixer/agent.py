"""Agent version: first a test that shows the bug, then the fix, then all tests. Every step really runs."""
import simple
from kit import llm, workshop

TRIES = 3
TEST = f"""You prove a bug in the Python code of DemoStore with a test, before anybody repairs it.
The comments and docstrings describe how the shop must work, and they are always right.
The report comes from a colleague who does not know the code, so it can be wrong about the place.
Write one small Python test file with imports and one or more functions test_... that use assert.
The test must fail now, and it must pass when the code follows its docstrings. Work out the expected values from the docstrings."""
TEST_SCHEMA = {"type": "object", "properties": {"test": {"type": "string"}}, "required": ["test"], "additionalProperties": False}


def prove(report, files, log):
    """Write a test until it really fails. Return the test or None."""
    answers, text = [], simple.question(report, files)
    for _ in range(TRIES):
        answer = llm.ask(TEST, text, TEST_SCHEMA, 8000)
        answers.append(answer)
        test = answer.data["test"]
        found = workshop.problems(workshop.run(files, [test])["runs"][0])
        log(f"{test.strip()}\n-> {'FAILS, so it shows the bug: ' + found[0] if found else 'passes, so it does not show the bug'}\n")
        if found and any("AssertionError" in line for line in found):
            return test, found, answers
        text += f"\n\nYOUR TEST\n{test}\n\nRESULT\n" + ("\n".join(found) if found else "It passes. The bug is in another place.")
    return None, [], answers


def fix(report, files, log=None):
    """Return the repaired files and the model answers. Without a proof or with a red test, nothing changes."""
    log = log or (lambda *_: None)
    test, found, answers = prove(report, files, log)
    if test is None:
        return files, answers
    text = f"{simple.question(report, files)}\n\nTHIS TEST SHOWS THE BUG\n{test}\n\nRESULT NOW\n" + "\n".join(found)
    for _ in range(TRIES):
        answer = llm.ask(f"{simple.RULES}\nReturn every changed file completely.", text, simple.SCHEMA, 8000)
        answers.append(answer)
        fixed = {**files, **{file["name"]: file["code"] for file in answer.data["files"]}}
        found = workshop.problems(workshop.run(fixed, [simple.OLD_TESTS, test])["runs"][0])
        log(f"Fix: {'all tests pass' if not found else found}\n")
        if not found:
            return fixed, answers
        text += "\n\nYOUR FIX\n" + simple.difference(files, fixed) + "\n\nTHESE TESTS FAIL\n" + "\n".join(found)
    return files, answers


if __name__ == "__main__":
    simple.main(fix)
