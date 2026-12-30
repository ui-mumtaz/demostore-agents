"""Agent version: three reviewers with different eyes. Then every claim must be proved by a test that really fails."""
import simple
from kit import cases, llm, workshop

LOOK = {
    "numbers": "Look only for wrong numbers: limits, rounding, plus and minus, a wrong order of steps.",
    "cases": "Look only for special cases: empty lists, zero, unknown products, the first and the last day, the same thing twice.",
    "callers": "Look only at the functions that use the changed code: does anything that they need work differently now?",
}
PROVE = """Somebody claims that a change in the code of DemoStore has a bug. Try to prove it with a test.
The docstrings and comments of the new code, and the text of the author, say how the shop must work now.
Write a small Python test file with imports and exactly one function test_... that uses assert. It must fail on the new code
only if the claim is true. Work out the expected value from the rules, not from the code.
If the claim is wrong, or if the author wanted this change, leave the test empty."""
PROVE_SCHEMA = {"type": "object", "properties": {"test": {"type": "string"}}, "required": ["test"], "additionalProperties": False}


def proof(case, claim, log):
    """Return True if the test passes on the old code and fails on the new code."""
    old, new = simple.versions(case)
    answer = llm.ask(PROVE, f"{simple.question(case)}\n\nCLAIM\n{claim['function']}: {claim['problem']}", PROVE_SCHEMA, 8000)
    test = answer.data["test"].strip()
    if not test:
        log(f"  {claim['function']}: no test, so no claim")
        return False, answer
    before, after = (workshop.problems(workshop.run(files, [test])["runs"][0]) for files in (old, new))
    good = not before and any("AssertionError" in line or "Error" in line for line in after)
    log(f"  {claim['function']}: {'PROVED ' + after[0] if good else 'not proved'}\n{test}\n")
    return good, answer


def review(case, prove=True, log=None):
    """Return the claims and the model answers. prove=False: believe all three reviewers."""
    log = log or (lambda *_: None)
    replies = cases.each(lambda eyes: llm.ask(f"{simple.RULES}\n{eyes}", simple.question(case), simple.SCHEMA, 8000), LOOK.values())
    claims = []
    for name, reply in zip(LOOK, replies):
        for claim in reply.data["claims"]:
            log(f"{name}: {claim['function']}: {claim['problem']}")
            if claim["function"] not in [known["function"] for known in claims]:  # one claim for one function
                claims.append(claim)
    if not prove:
        return claims, replies
    checks = cases.each(lambda claim: proof(case, claim, log), claims, workers=2)
    return [claim for claim, (good, _) in zip(claims, checks) if good], replies + [answer for _, answer in checks]


if __name__ == "__main__":
    simple.main(review)
