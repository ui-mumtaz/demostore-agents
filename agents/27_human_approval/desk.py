"""The cash desk of the shop. It is a system of its own: when our agent crashes, the desk still knows what it has paid."""
import json
import sqlite3
from pathlib import Path

ORDERS = json.loads(Path(__file__).with_name("orders.json").read_text("utf-8"))


class Desk:
    def __init__(self, file=":memory:"):
        self.db = sqlite3.connect(file)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS actions (key TEXT UNIQUE, do TEXT, order_id TEXT, cents INTEGER)")

    def run(self, action, key=None):
        """Really do it. With a key, the desk does the same thing only once. Return False if it was done before."""
        with self.db:
            done = self.db.execute("INSERT OR IGNORE INTO actions VALUES (?, ?, ?, ?)",
                                   (key, action["do"], action["order"], action["cents"]))
        return done.rowcount == 1

    def log(self):
        return [dict(zip(("do", "order", "cents"), row)) for row in self.db.execute("SELECT do, order_id, cents FROM actions ORDER BY rowid")]

    def close(self):
        self.db.close()
