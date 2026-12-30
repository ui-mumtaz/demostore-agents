"""A very large API result: 600 delivery records. Always the same, because the random numbers start at the same place."""
import json
import random
import sys
from datetime import date, timedelta

TODAY = date(2026, 11, 30)


def build():
    rng, rows = random.Random(9), []
    for number in range(600):
        sent = date(2026, 11, 1) + timedelta(days=rng.randrange(25))
        promised = sent + timedelta(days=4)
        arrived = sent + timedelta(days=rng.choices([1, 2, 3, 4, 5, 6, 9], [15, 25, 25, 20, 7, 5, 3])[0])
        rows.append({
            "delivery": f"P-{7000 + number}", "order": f"D-{3000 + number}",
            "carrier": rng.choice(["Swift", "Parcelo", "Blue Van", "Nordex"]),
            "region": rng.choice(["North", "South", "East", "West"]), "value_euros": rng.randint(900, 25000) / 100,
            "sent_on": sent.isoformat(), "promised_on": promised.isoformat(),
            "arrived_on": arrived.isoformat() if arrived <= TODAY and rng.random() < 0.94 else None,
            "weight_grams": rng.randint(100, 9000), "signed": rng.random() < 0.6,
        })
    return rows


ROWS = build()[:40] if "--small" in sys.argv else build()
TEXT = "\n".join(json.dumps(row) for row in ROWS)
RULE = ("A delivery is late if it arrived after the promised day, or if it has not arrived (arrived_on is null) "
        "and the promised day is before today. Today is 2026-11-30.")
