"""Simple version: the model reads all logs at once and names the service that started the problem."""
import argparse

import incidents
from kit import cases, llm

SYSTEM = "The checkout of DemoStore is failing. Read the logs of all services. Which service started the problem, and why?"
HELP = """
The loudest service often only suffers, because it waits for another one. Follow "no answer from" to the end of the chain.
A new version or a warning can also be harmless: does it fit the time and the kind of the problem?"""
SCHEMA = {
    "type": "object",
    "properties": {"reason": {"type": "string"}, "service": {"type": "string", "enum": list(incidents.CALLS)}},
    "required": ["reason", "service"],
    "additionalProperties": False,
}


def text(logs, names=None):
    return "\n\n".join(f"=== {name} ===\n" + "\n".join(logs[name]) for name in names or logs)


def find(logs, clear=False, short=False, log=lambda *_: None):
    """Return the service and the model answers."""
    calls = "\n".join(f"{name} calls {', '.join(others) or 'nobody'}" for name, others in incidents.CALLS.items())
    if short:  # the same filter that the agent has
        logs = {name: [line for line in lines if incidents.bad(line)][:60] for name, lines in logs.items()}
    answer = llm.ask(SYSTEM + (HELP if clear else ""), f"WHO CALLS WHOM\n{calls}\n\n{text(logs)}", SCHEMA, 8000,
                     effort="medium" if clear else "low")
    log(f"{answer.input_tokens:,} input tokens\n{answer.data['reason']}")
    return answer.data["service"], [answer]


def main(find):
    parser = argparse.ArgumentParser()
    parser.add_argument("case", type=int)
    parser.add_argument("--loud", action="store_true", help="the suffering services write five times as much")
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    args = parser.parse_args()
    case = cases.load(__file__)[args.case - 1]
    logs = incidents.logs(case, args.loud)
    print(incidents.summary(logs), "\n")
    service, _ = find(logs, log=print, **({"first": True} if args.first else {}))
    print(f"\nAnswer: {service}   Right: {case['cause']}")


if __name__ == "__main__":
    main(find)
