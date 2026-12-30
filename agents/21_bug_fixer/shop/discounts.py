"""Discounts. A customer gets the better one of two discounts, never both."""
from money import percent

# Spent in the last year, in cents, and the discount in percent. The best level that is reached counts.
LEVELS = [(20_000, 3), (50_000, 5), (100_000, 8)]


def member_rate(spent):
    """A level is reached if the customer spent this sum or more."""
    rate = 0
    for limit, percent_off in LEVELS:
        if spent >= limit:
            rate = percent_off
    return rate


def voucher_value(voucher, goods):
    """A voucher has a value in cents and a smallest order. It never takes more than the goods cost."""
    if voucher is None or goods < voucher["smallest_order"]:
        return 0
    return min(voucher["value"], goods)


def discount(goods, spent, voucher=None):
    """Return the discount in cents for goods of this price."""
    return max(percent(goods, member_rate(spent)), voucher_value(voucher, goods))
