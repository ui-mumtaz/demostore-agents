"""Agent version: small actions run at once. Risky ones wait for a manager, and the waiting survives a crash."""
import argparse
import json
import sqlite3
from pathlib import Path

import desk
import simple
from kit import cases

LIMIT = 10_000  # cents. Refunds above 100 euros need a manager.
WORK = Path(__file__).parent.parent.parent / "work/27_human_approval"


def risky(action):
    return action["do"] == "cancel" or action["do"] == "refund" and action["cents"] > LIMIT


class Office:
    """Every email has one state: waiting, approved, refused or done. Each step is saved before the next one begins."""

    def __init__(self, shop, file=":memory:"):
        self.shop = shop
        self.db = sqlite3.connect(file)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS mails (id INTEGER PRIMARY KEY, action TEXT, state TEXT)")

    def close(self):
        self.db.close()

    def list(self, state):
        return [(number, json.loads(action)) for number, action in
                self.db.execute("SELECT id, action FROM mails WHERE state = ? ORDER BY id", (state,))]

    def _move(self, number, old, new):
        """Change the state only if it is still the old one. Return True for exactly one caller."""
        with self.db:
            return self.db.execute("UPDATE mails SET state = ? WHERE id = ? AND state = ?", (new, number, old)).rowcount == 1

    def finish(self, crash=None):
        """Do everything that is approved. After a crash, this simply runs again."""
        for number, action in self.list("approved"):
            self.shop.run(action, key=f"mail-{number}")  # the desk knows this key, so a second try pays nothing
            if number == crash:
                raise SystemExit(f"CRASH: mail {number} was paid, but not saved as done")
            self._move(number, "approved", "done")

    def work(self, data, stop=None):
        """Read all new emails. Return the model answers."""
        answers = []
        self.finish()
        for case in data[:stop]:
            if self.db.execute("SELECT 1 FROM mails WHERE id = ?", (case["id"],)).fetchone():
                continue  # we know this email already
            action, answer = simple.read(case)
            answers.append(answer)
            with self.db:
                self.db.execute("INSERT INTO mails VALUES (?, ?, ?)",
                                (case["id"], json.dumps(action), "waiting" if risky(action) else "approved"))
            self.finish()
        return answers

    def decide(self, number, yes, crash=None):
        """The manager decides. A second click changes nothing. Return False if nothing was waiting."""
        moved = self._move(number, "waiting", "approved" if yes else "refused")
        self.finish(crash)
        return moved


class FirstOffice:
    """Before the fix: the waiting list lives only in the memory, and a click on approve always pays."""

    def __init__(self, shop, file=None):
        self.shop, self.waiting = shop, {}

    def close(self):
        pass

    def list(self, state):
        return list(self.waiting.items())

    def work(self, data, stop=None):
        answers = []
        for case in data[:stop]:
            action, answer = simple.read(case)
            answers.append(answer)
            if risky(action):
                self.waiting[case["id"]] = action
            else:
                self.shop.run(action)
        return answers

    def decide(self, number, yes, crash=None):
        if yes and number in self.waiting:
            self.shop.run(self.waiting[number])
            if number == crash:
                raise SystemExit(f"CRASH: mail {number} was paid, but not saved as done")
        return True


def main():
    """The state is in the folder work, so every command can be a new start of the program."""
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["new", "read", "list", "approve", "refuse", "desk"])
    parser.add_argument("number", type=int, nargs="?")
    parser.add_argument("--crash", action="store_true", help="stop the program right after the payment")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    files = [WORK / "desk.db", WORK / "office.db"]
    if args.command == "new":  # only our own two demo files
        for file in files:
            file.unlink(missing_ok=True)
        return print("Everything is empty.")
    shop = desk.Desk(files[0])
    office = Office(shop, files[1])
    try:
        if args.command == "read":
            print(f"Emails read: {len(office.work(cases.load(__file__), args.number))}")
        elif args.command in ("approve", "refuse"):
            changed = office.decide(args.number, args.command == "approve", args.number if args.crash else None)
            print(f"{args.command} {args.number}: " + ("saved" if changed else "nothing was waiting, so nothing happens"))
        elif args.command == "desk":
            print("\n".join(f"{row['do']:<13}{row['order']}  {row['cents'] / 100:>8.2f}" for row in shop.log()))
            return None
        for number, action in office.list("waiting"):
            print(f"  waiting: mail {number}, {action['do']} {action['order']}, {action['cents'] / 100:.2f} euros")
        print(f"Actions at the desk: {len(shop.log())}")
    finally:
        office.close()
        shop.close()


if __name__ == "__main__":
    main()
