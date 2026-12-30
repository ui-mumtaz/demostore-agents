"""Agent version: one worker for each rule, all at the same time, joined in code."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait

import simple
from kit import cases, llm
from kit.budget import BudgetError
from kit.llm import ReplayMissing


def worker(contract, number, broken=(), warm=False):
    """Check one rule. broken is only for the demo: these workers stop with an error."""
    if number in broken:
        raise TimeoutError("the model did not answer in time")
    contract, rule = f"CONTRACT\n{contract}\n\n", f"RULE\n{simple.RULES[number]}"
    if warm:
        return llm.ask(simple.SYSTEM, rule, simple.CHECK, shared=contract)
    return llm.ask(simple.SYSTEM, contract + rule, simple.CHECK)


def check(contract, broken=(), warm=False):
    """Return {rule number: pass, fail or not checked} and the model answers.

    warm=True: the fix. Worker 1 goes first and the provider keeps the contract in its cache,
    so the other workers can read it for a lower price.
    """
    results, answers = {}, []
    with ThreadPoolExecutor(len(simple.RULES)) as pool:
        jobs = {}
        for number in simple.RULES:
            jobs[number] = pool.submit(worker, contract, number, broken, warm)
            if warm and number == 1:
                wait([jobs[number]])
    for number, job in jobs.items():
        error = job.exception()
        if isinstance(error, (BudgetError, ReplayMissing)):
            raise error  # not a worker problem: stop the whole run
        if error:
            results[number] = "not checked"  # never "pass"
        else:
            results[number] = job.result().data["answer"]
            answers.append(job.result())
    return results, answers


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("contract", type=int)
    parser.add_argument("--fail", type=int, nargs="*", default=[])
    args = parser.parse_args()
    results, answers = check(cases.load(__file__)[args.contract - 1]["contract"], args.fail)
    for number, result in results.items():
        print(f"{number:>2}  {result:<12}{simple.RULES[number]}")
    missing = [number for number, result in results.items() if result == "not checked"]
    print(f"Checked {len(answers)} of {len(simple.RULES)} rules.", f"A person must check: {missing}" if missing else "")
