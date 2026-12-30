"""A small sales database, and a read-only way to ask it."""
import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

FILE = Path(__file__).with_name("shop.db")
MAX_ROWS = 50
SCHEMA = """CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT, type TEXT, since TEXT);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price_cents INTEGER);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, ordered_on TEXT, status TEXT, payment TEXT, shipping_cents INTEGER);
CREATE TABLE order_lines (order_id INTEGER, product_id INTEGER, quantity INTEGER, price_cents INTEGER);"""


def build():
    """Always the same data, because the random numbers start at the same place."""
    rng = random.Random(7)
    names = "Mira Tom Lena Paul Sofia Ben Nora Emil Ida Jon Kaya Leo Maja Nils Olga Piet Rosa Sam Tilda Uwe".split()
    things = [("Kettle", "KIT", 3900), ("Pan", "KIT", 5200), ("Mug set", "KIT", 2200), ("Lamp", "LIV", 2400),
              ("Blanket", "LIV", 4800), ("Clock", "LIV", 1900), ("Tent", "OUT", 11900), ("Bag", "OUT", 5900),
              ("Bottle", "OUT", 2100), ("Speaker", "TEC", 3500), ("Headset", "TEC", 4200), ("Charger", "TEC", 1500)]
    FILE.unlink(missing_ok=True)
    with closing(sqlite3.connect(FILE)) as db:
        db.executescript(SCHEMA)
        for number in range(1, 61):
            db.execute("INSERT INTO customers VALUES (?,?,?,?,?)",
                       (number, f"{names[number % 20]} {chr(65 + number // 3)}.", rng.choice(["N", "S", "E", "W"]),
                        rng.choice(["PRV", "PRV", "PRV", "BUS"]), f"{rng.randint(2022, 2026)}-{rng.randint(1, 12):02d}-01"))
        for number, (name, category, price) in enumerate(things, 1):
            db.execute("INSERT INTO products VALUES (?,?,?,?)", (number, name, category, price))
        for number in range(1, 601):
            day = date(2026, 1, 1) + timedelta(days=rng.randrange(334))
            status = rng.choices(["DLV", "SHP", "NEW", "CXL", "RTN"], [70, 8, 6, 9, 7])[0]
            db.execute("INSERT INTO orders VALUES (?,?,?,?,?,?)",
                       (number, rng.randint(1, 55), day.isoformat(), status,
                        rng.choices(["CC", "INV", "WAL"], [5, 3, 2])[0], rng.choice([0, 390])))
            for product in rng.sample(range(1, 13), rng.randint(1, 3)):
                price = things[product - 1][2]
                db.execute("INSERT INTO order_lines VALUES (?,?,?,?)",
                           (number, product, rng.randint(1, 4), price if rng.random() < 0.8 else int(price * 0.9)))
        db.commit()


def run(sql):
    """Run one query. The connection can only read, and it stops after two seconds of work."""
    import time

    if not FILE.exists():
        build()
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
    end = time.monotonic() + 2
    with closing(sqlite3.connect(f"{FILE.as_uri()}?mode=ro", uri=True)) as db:
        db.set_authorizer(lambda what, *_: sqlite3.SQLITE_OK if what in allowed else sqlite3.SQLITE_DENY)
        db.set_progress_handler(lambda: time.monotonic() > end, 10_000)
        return [list(row) for row in db.execute(sql).fetchmany(MAX_ROWS)]
