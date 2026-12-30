"""Agent version: choose some suspects, check each one alone, and compare only those that survive."""
import simple
import incidents
from kit import cases, llm

SUSPECTS = 4
CHECK = """The checkout of DemoStore is failing. Somebody says that one service started the problem. Check only this claim.
You see the logs of this service and an overview of all services. Normal lines are left out.
suffers: it only waits for another service. started: it has a problem of its own that fits the time.
harmless: it has something strange that does not fit the problem."""
CHECK_SCHEMA = {
    "type": "object",
    "properties": {"proof": {"type": "string"}, "result": {"type": "string", "enum": ["started", "suffers", "harmless"]}},
    "required": ["proof", "result"],
    "additionalProperties": False,
}
CHOOSE = f"""{simple.SYSTEM}
Only these services are still possible. Their logs follow, without the normal lines.{simple.HELP}"""


def suspects(logs, first=False):
    """Code makes the list, so it costs nothing."""
    strange = {name: [line for line in lines if incidents.bad(line)] for name, lines in logs.items()}
    if first:  # before the fix: the loudest services
        return sorted(strange, key=lambda name: -len(strange[name]))[:SUSPECTS]
    own = {name: [line for line in lines if "no answer from" not in line] for name, lines in strange.items()}
    blamed = {line.split("no answer from ")[1].split()[0] for lines in strange.values() for line in lines if "no answer from" in line}
    # The fix: who is blamed by others, and who has a problem of its own? The number of lines does not count.
    points = {name: 2 * (name in blamed) + bool(own[name]) for name in logs}
    return [name for name in sorted(points, key=lambda name: -points[name]) if points[name]][:SUSPECTS]


def find(logs, log=lambda *_: None, first=False):
    """Return the service and the model answers."""
    names, overview = suspects(logs, first), incidents.summary(logs)
    short = {name: [line for line in lines if incidents.bad(line)][:60] for name, lines in logs.items()}

    def check(name):
        return llm.ask(CHECK, f"CLAIM\n{name} started the problem.\n\nOVERVIEW\n{overview}\n\n{simple.text(short, [name])}",
                       CHECK_SCHEMA, 8000)

    answers = cases.each(check, names)
    for name, answer in zip(names, answers):
        log(f"{name}: {answer.data['result']}. {answer.data['proof']}")
    alive = [name for name, answer in zip(names, answers) if answer.data["result"] == "started"]
    if len(alive) == 1:
        return alive[0], answers
    left = alive or names
    answer = llm.ask(CHOOSE, f"OVERVIEW\n{overview}\n\n{simple.text(short, left)}", simple.SCHEMA, 8000)
    log(f"Compare {', '.join(left)}: {answer.data['reason']}")
    return answer.data["service"], [*answers, answer]


if __name__ == "__main__":
    simple.main(find)
