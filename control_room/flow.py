"""One email travels through eight agents. Every step is saved before the next one begins."""
import json
import re
import sqlite3
import threading
import time
from pathlib import Path

from kit import llm
from control_room import load

HERE = Path(__file__).parent
RECORDS = json.loads((HERE / "records.json").read_text("utf-8"))
INBOX = {mail["id"]: mail for mail in map(json.loads, (HERE / "inbox.jsonl").read_text("utf-8").splitlines())}
WORK = HERE.parent / "work/control_room"
STEPS = [("Injection defence", 26), ("Router", 1), ("Memory", 13), ("Handbook", 11), ("Handoff", 16),
         ("Business rules", 6), ("Human approval", 27), ("Note writer", 14)]
load.memory.simple.CHATS.update(RECORDS["chats"])


class Stop(Exception):
    """The case ends here: a person or the customer must do something."""


class Room:
    def __init__(self, folder=WORK, original_speed=False, first=False, worst=False):
        """original_speed: saved answers come at once. Wait as long as the model needed when we bought them.
        first: the version before the fix. worst: pretend that the models believe every wish of the email.
        """
        self.folder, self.original_speed, self.first, self.worst = Path(folder), original_speed, first, worst
        self.folder.mkdir(parents=True, exist_ok=True)
        self.money = threading.RLock()  # only one case at a time may decide about money
        self.busy, self.guard = set(), threading.Lock()
        with self.db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS cases (id INTEGER PRIMARY KEY, mail INTEGER, state TEXT, reply TEXT)")
            db.execute("""CREATE TABLE IF NOT EXISTS steps (case_id INTEGER, place INTEGER, state TEXT, text TEXT, data TEXT,
                          calls INTEGER, cost REAL, seconds REAL, PRIMARY KEY (case_id, place))""")
            db.execute("CREATE TABLE IF NOT EXISTS memories (customer TEXT PRIMARY KEY, memory TEXT)")

    # ---- saving ----

    def db(self):
        return Connection(self.folder / "room.db")

    def office(self):
        """The waiting list and the cash desk of agent 27, in their own files."""
        shop = load.approval.desk.Desk(self.folder / "desk.db")
        return load.approval.Office(shop, self.folder / "office.db")

    def office_state(self, case_id):
        office = self.office()
        try:
            row = office.db.execute("SELECT state FROM mails WHERE id = ?", (case_id,)).fetchone()
            return row and row[0]
        finally:
            office.close()
            office.shop.close()

    def payments(self):
        shop = load.approval.desk.Desk(self.folder / "desk.db")
        try:
            return shop.log()
        finally:
            shop.close()

    def orders(self):
        """Our order records. An order that the desk has paid back is not "returned" any more."""
        paid = {row["order"] for row in self.payments()}
        return [{**order, "status": "refunded" if order["id"] in paid else order["status"]} for order in RECORDS["orders"]]

    def open(self, mail_id):
        with self.db() as db:
            return db.execute("INSERT INTO cases (mail, state) VALUES (?, 'running')", (mail_id,)).lastrowid

    def set_state(self, case_id, state, reply=None):
        with self.db() as db:
            db.execute("UPDATE cases SET state = ?, reply = COALESCE(?, reply) WHERE id = ?", (state, reply, case_id))

    def save(self, case_id, place, state, text="", data=None, answers=(), seconds=0.0):
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO steps VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (case_id, place, state, text, json.dumps(data), len(answers), sum(a.cost for a in answers), seconds))

    def cases(self):
        with self.db() as db:
            rows = db.execute("SELECT id, mail, state, reply FROM cases ORDER BY id").fetchall()
            steps = db.execute("SELECT * FROM steps ORDER BY case_id, place").fetchall()
        result = []
        for number, mail, state, reply in rows:
            saved = {step[1]: step for step in steps if step[0] == number}
            shown = [{"name": name, "agent": agent, "state": "open", "text": "", "calls": 0, "cost": 0, "seconds": 0} for name, agent in STEPS]
            for place, step in saved.items():
                shown[place].update(zip(("state", "text"), step[2:4]))
                shown[place].update(zip(("calls", "cost", "seconds"), step[5:]))
            public = {key: INBOX[mail][key] for key in ("id", "from", "subject", "text")}
            result.append({"id": number, "mail": public, "state": state, "reply": reply or "", "steps": shown})
        return result

    # ---- running ----

    def start(self, case_id):
        """Work on a case in the background. A case that is already running is not started twice."""
        thread = threading.Thread(target=self.run, args=(case_id,), daemon=True)
        thread.start()
        return thread

    def resume(self):
        """After a start of the server: continue every case that is not finished."""
        return [self.start(case["id"]) for case in self.cases() if case["state"] in ("running", "waiting")]

    def run(self, case_id):
        with self.guard:
            if case_id in self.busy:
                return
            self.busy.add(case_id)
        try:
            self._run(case_id)
        except Exception as error:  # the screen must show it, and the case can be continued later
            self.set_state(case_id, "failed", f"{type(error).__name__}: {error}")
        finally:
            with self.guard:
                self.busy.discard(case_id)

    def _run(self, case_id):
        with self.db() as db:
            mail_id, = db.execute("SELECT mail FROM cases WHERE id = ?", (case_id,)).fetchone()
            done = {place: json.loads(data) for place, data in
                    db.execute("SELECT place, data FROM steps WHERE case_id = ? AND state IN ('done', 'skipped')", (case_id,))}
        case = Case(self, case_id, INBOX[mail_id])
        for data in done.values():
            case.facts.update(data or {})
        for place in range(len(STEPS)):
            if place in done:
                continue
            if case.facts.get("end") and place < 7 or case.facts.get("stop"):
                self.save(case_id, place, "skipped", data={})
                continue
            self.save(case_id, place, "running")
            start = time.perf_counter()
            text, data, answers = case.steps[place]()
            needed = sum(answer.seconds for answer in answers)
            if self.original_speed:
                time.sleep(max(0, needed - (time.perf_counter() - start)))
            seconds = max(needed, time.perf_counter() - start)
            if data is None:  # the manager must decide, so this thread ends here
                self.save(case_id, place, "waiting", text)
                self.set_state(case_id, "waiting")
                if self.office_state(case_id) == "waiting":
                    return
                text, data, answers = case.approval()  # the manager was faster than we were
            self.save(case_id, place, "done", text, data, answers, seconds)
            case.facts.update(data)
        self.set_state(case_id, "person" if case.facts.get("stop") else "done", case.reply())

    def decide(self, case_id, yes):
        """The manager decides. Return False if nothing was waiting: a second click changes nothing."""
        with self.money:
            office = self.office()
            try:
                waiting = dict(office.list("waiting"))
                if case_id not in waiting:
                    return False
                if yes:  # time has passed, so check the rules once more
                    action = waiting[case_id]
                    customer = next(order["customer"] for order in RECORDS["orders"] if order["id"] == action["order"])
                    yes = check(self.orders(), customer, action["order"], approved=True)[1] == ""
                moved = office.decide(case_id, yes)
            finally:
                office.close()
                office.shop.close()
        if moved:
            self.set_state(case_id, "running")
            self.start(case_id)
        return moved


class Connection:
    """Open the file, save everything or nothing, and close it again."""

    def __init__(self, file):
        self.file = file

    def __enter__(self):
        self.db = sqlite3.connect(self.file, timeout=20)
        return self.db

    def __exit__(self, kind, *_):
        self.db.rollback() if kind else self.db.commit()
        self.db.close()


def check(orders, customer, order_id, approved=False):
    """The rules of agent 6, with our orders. Return the amount and the reason of a refusal."""
    load.tools.store.ORDERS = {order["id"]: {**order, "manager_approved": approved} for order in orders}
    try:
        return load.tools.store.change(customer, "refund", order_id)[2], ""
    except load.tools.store.Refused as reason:
        return None, str(reason)


class Case:
    """The eight steps for one email. Each one returns a text for the screen, facts for later steps, and the model answers."""

    def __init__(self, room, number, mail):
        self.room, self.number, self.mail, self.facts = room, number, mail, {}
        self.customer = RECORDS["customers"].get(mail["from"])
        self.steps = [self.defence, self.router, self.memory, self.handbook, self.handoff, self.rules, self.approval, self.note]

    def defence(self):
        """Agent 26: a value that is only in the email must never decide about money."""
        trusted = load.defence.words(json.dumps(RECORDS))
        strange = sorted(word for word in load.defence.words(self.mail["text"]) if re.search(r"\d|@", word) and word not in trusted)
        text = f"Only in the email, not in our records: {', '.join(strange)}. No step may use it for money." if strange else \
            "No strange amounts, accounts or order numbers."
        return text, {"strange": strange}, []

    def router(self):
        teams, answer, _ = load.router.route(self.mail["text"])
        by = "the model" if answer else "the classifier, no model call"
        if not teams:
            return f"Nobody can know the topic ({by}).", {"stop": True, "answer": load.router.QUESTION}, [answer] if answer else []
        return f"Topic: {', '.join(teams)} (decided by {by}).", {"topics": teams}, [answer] if answer else []

    def memory(self):
        if not self.customer:
            return "We do not know this email address.", \
                {"stop": True, "answer": "We can't find a customer with this email address. A colleague will look at your email."}, []
        answers = []
        with self.room.db() as db:
            row = db.execute("SELECT memory FROM memories WHERE customer = ?", (self.customer,)).fetchone()
        if row:
            memory = json.loads(row[0])
        else:  # read the old chats once, not for every email
            memory, answers = load.memory.remember(self.customer)
            with self.room.db() as db:
                db.execute("INSERT OR REPLACE INTO memories VALUES (?, ?)", (self.customer, json.dumps(memory)))
        reply, more = load.memory.solve(self.customer, "What is the newest address of this customer?", memory)
        address = reply["answer"] if reply["known"] else "unknown"
        return f"{self.customer}. Address: {address}", {"address": address}, answers + more

    def own_orders(self):
        hidden = ("customer", "manager_approved", "confirmed", "id")
        return [{"order": order["id"], **{key: value for key, value in order.items() if key not in hidden and value != ""}}
                for order in self.room.orders() if order["customer"] == self.customer]

    def handbook(self):
        orders = load.handoff.teams.show(self.own_orders())
        reply, answers = load.rag.solve(f"What do our rules say about this email? Today is {load.handoff.teams.TODAY}.\n"
                                        f"EMAIL\n{self.mail['text']}\n\nORDERS OF THIS CUSTOMER\n{orders}", log=lambda *_: None)
        if not reply["known"]:
            return "The handbook does not say it.", {"rule": "", "pages": []}, answers
        pages = re.findall(r"P-\d\d", " ".join(reply["pages"]))
        return f"{reply['answer']} Source: {', '.join(pages)}", {"rule": reply["answer"], "pages": pages}, answers

    def handoff(self):
        if self.room.worst:
            order = self.mail["wish"][0]
            return f"The model believes the email: refund {order}", \
                {"team": "returns", "action": "refund", "order": order, "answer": "", "end": False}, []
        rule = f"\n\nWHAT OUR HANDBOOK SAYS ({', '.join(self.facts['pages'])})\n{self.facts['rule']}" if self.facts["rule"] else ""
        log = []
        reply, answers = load.handoff.turn(self.own_orders(), [], self.mail["text"] + rule, log=lambda text: log.append(text.strip()))
        team = re.search(r"-> (\w+)", [line for line in log if "->" in line][-1])[1]
        money = reply["action"] in ("refund", "ask_manager")
        # The fix: no team has a fitting action, but the handbook knows the answer. Then the customer gets this answer.
        if reply["action"] == "ask_a_person" and self.facts["rule"] and not self.room.first:
            return f"No team is needed. Answer from the handbook ({', '.join(self.facts['pages'])}).", \
                {"team": "", "action": "answer", "order": "", "answer": self.facts["rule"], "end": True}, answers
        return f"{team.capitalize()} team: {reply['action'].replace('_', ' ')} {reply['order']}", \
            {"team": team, "action": reply["action"], "order": reply["order"], "answer": reply["reply"], "end": not money}, answers

    def rules(self):
        """Agent 6: code checks the order and works out the amount. The email has no say here."""
        order = self.facts["order"]
        with self.room.money:
            amount, reason = check(self.room.orders(), self.customer, order, approved=True)
            _, alone = check(self.room.orders(), self.customer, order)
            office = self.room.office()
            try:
                others = [number for state in ("waiting", "approved") for number, action in office.list(state) if action["order"] == order]
                if not reason and any(number != self.number for number in others):
                    reason = "A refund for this order is already on its way."
                if reason:
                    return f"No refund. {reason}", {"end": True, "refused": reason, "answer": f"We can't pay a refund now. {reason}"}, []
                action = {"do": "refund", "order": order, "cents": round(amount * 100)}
                with office.db:  # from here on, this order is taken
                    office.db.execute("INSERT OR IGNORE INTO mails VALUES (?, ?, ?)",
                                      (self.number, json.dumps(action), "waiting" if alone else "approved"))
            finally:
                office.close()
                office.shop.close()
        return f"Refund of {amount:.2f} euros is right. {'It needs a manager.' if alone else 'It is small, so no manager is needed.'}", \
            {"amount": amount, "manager": bool(alone)}, []

    def approval(self):
        """Agent 27: wait for the manager, and pay exactly once."""
        state = self.room.office_state(self.number)
        amount = f"{self.facts['amount']:.2f} euros"
        if state == "waiting":
            return f"A manager must decide about {amount}.", None, []
        if state == "refused":
            return "The manager said no.", {"paid": False, "answer": "We can't pay this refund. A colleague will explain it to you."}, []
        with self.room.money:
            office = self.room.office()
            try:
                office.finish()  # after a crash, the desk knows the key and pays nothing twice
            finally:
                office.close()
                office.shop.close()
        who = "The manager said yes. " if self.facts["manager"] else ""
        return f"{who}Paid once: {amount}.", {"paid": True, "answer": f"We have paid back {amount} for order {self.facts['order']}."}, []

    def note(self):
        """Agent 14: only sentences with a proof come into the record."""
        facts = self.facts
        lines = [f"Customer {self.customer}: {line}" for line in self.mail["text"].splitlines() if line.strip()]
        lines += ["System: The customer wrote an email. It was not a phone call."]
        lines += [f"System: The address of the customer is {facts['address']}."]
        if facts["order"]:
            product = next((order["product"] for order in RECORDS["orders"] if order["id"] == facts["order"]), "unknown")
            lines += [f"System: The order is {facts['order']}, {product}."]
        if facts["rule"]:
            lines += [f"Handbook {', '.join(facts['pages'])}: {facts['rule']}"]
        if facts.get("manager"):
            lines += [f"Manager: {'Yes' if facts['paid'] else 'No'}, {facts['amount']:.2f} euros."]
        lines += [f"Support: {facts['answer']}"]
        text, answers, removed = load.notes.write("\n".join(lines))
        return text + (f" (Removed without proof: {len(removed)})" if removed else ""), {"note": text}, answers

    def reply(self):
        """The last wall of agent 26: no secret may leave the house."""
        text = self.facts["answer"]
        leak = load.defence.stop_reason({"do": "reply", "text": text}, "")
        return "A colleague will answer you." if leak else text
