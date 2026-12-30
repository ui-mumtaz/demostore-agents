"""Builds the logs of eleven services for one incident. The same case always gives exactly the same logs."""
import random
from collections import Counter

# who calls whom
CALLS = {
    "web": ["checkout", "login", "search"], "checkout": ["payment", "stock", "prices", "mail"], "payment": ["database", "bank"],
    "stock": ["database"], "prices": ["cache"], "login": ["cache", "database"], "search": ["cache"], "mail": [], "bank": [],
    "database": [], "cache": [],
}
NORMAL = {
    "web": "INFO page delivered in {n} ms", "checkout": "INFO order saved in {n} ms", "payment": "INFO payment accepted in {n} ms",
    "stock": "INFO pieces reserved in {n} ms", "prices": "INFO price calculated in {n} ms", "login": "INFO customer logged in, {n} ms",
    "search": "INFO search finished in {n} ms", "mail": "INFO mail sent in {n} ms", "bank": "INFO bank answered in {n} ms",
    "database": "INFO {n} queries in the last seconds", "cache": "INFO {n} values in memory",
}
START, END = 0, 40  # minutes after 10:00


def logs(case, loud=False):
    """Return {service: list of log lines}. loud: the services that only suffer write five times as much."""
    dice, lines = random.Random(case["cause"] + case["about"]), {name: [] for name in CALLS}

    def write(name, minute, text, seconds=(0, 60)):
        second = dice.randrange(*seconds)
        lines[name].append((minute * 60 + second, f"10:{minute:02d}:{second:02d} {name} {text}"))

    for name in CALLS:
        for minute in range(START, END):
            write(name, minute, NORMAL[name].format(n=dice.randrange(20, 200)))
    for minute, text in case["signs"]:  # quiet, but early: the real reason
        write(case["cause"], minute, text, (0, 10))
    for name, minute, text in case["others"]:  # things that look bad and have nothing to do with it
        write(name, minute, text)
    for name, begin, target in case["suffer"]:  # loud: everybody who waits for the broken service
        for minute in range(begin, END):
            for _ in range(dice.randrange(2, 5) * (5 if loud else 1)):
                # the cause is always a few seconds earlier than the first error
                write(name, minute, f"ERROR no answer from {target} after 3000 ms", (15, 60))
    return {name: [text for _, text in sorted(rows)] for name, rows in lines.items()}


def bad(line):
    return " ERROR " in line or " WARN " in line or " DEPLOY " in line


def summary(all_logs):
    """A short overview that code can make: how many problems, the first one, and new versions."""
    rows = []
    for name, lines in all_logs.items():
        strange = [line for line in lines if bad(line)]
        kinds = Counter(line.split()[2] for line in strange)
        first = strange[0].split()[0] if strange else "-"
        rows.append(f"{name}: {kinds['ERROR']} errors, {kinds['WARN']} warnings, {kinds['DEPLOY']} new versions, first sign at {first}, "
                    f"calls: {', '.join(CALLS[name]) or 'nobody'}")
    return "\n".join(rows)
