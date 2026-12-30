"""Invoices. All prices of the shop already include the tax."""
from datetime import timedelta

from money import euros


def tax_inside(gross, rate):
    """The tax that is inside of a price, rounded to the nearest cent. 119 cents with 19 percent contain 19 cents."""
    return (gross * rate * 2 + 100 + rate) // (2 * (100 + rate))


def tax_table(lines):
    """Return {rate: tax}. The prices with the same rate are added first, and then the tax is calculated once."""
    sums = {}
    for line in lines:
        sums[line["rate"]] = sums.get(line["rate"], 0) + line["price"] * line["count"]
    return {rate: tax_inside(gross, rate) for rate, gross in sums.items()}


def last_pay_day(day, business=False):
    """14 days, or 30 days for a business customer."""
    return day + timedelta(days=30 if business else 14)


def reminder_fee(open_cents, number):
    """The first reminder is free. The second costs 5 euros and 1 percent of the open sum, the third 10 euros and 1 percent."""
    if number < 2:
        return 0
    return {2: 500}.get(number, 1000) + (open_cents + 50) // 100


def text(number, lines):
    total = sum(line["price"] * line["count"] for line in lines)
    return f"Invoice {number}: {euros(total)} euros"
