"""The final check. No version ever sees these tests."""
from datetime import date

import orders
from dates import add_workdays, last_return_day
from discounts import discount, member_rate, voucher_value
from invoices import last_pay_day, reminder_fee, tax_inside, tax_table
from money import euros, percent, share
from orders import refund, total
from points import points_for, valid_points, worth
from shipping import shipping
from stock import available, release, reserve, ship


def line(price, count=1, grams=500, rate=19):
    return {"price": price, "count": count, "grams": grams, "rate": rate}


def test_percent():
    assert [percent(50, 5), percent(250, 1), percent(150, 3), percent(100, 5)] == [3, 3, 5, 5]


def test_share():
    assert share(1000, [1, 1, 1]) == [334, 333, 333] and share(100, [3, 3, 3, 3, 3, 3, 3]) == [15, 15, 14, 14, 14, 14, 14]
    assert share(0, [1, 2]) == [0, 0]


def test_euros():
    assert [euros(5), euros(-5), euros(-1250), euros(100)] == ["0.05", "-0.05", "-12.50", "1.00"]


def test_levels():
    assert [member_rate(x) for x in (19_999, 20_000, 49_999, 50_000, 99_999, 100_000, 900_000)] == [0, 3, 3, 5, 5, 8, 8]


def test_vouchers():
    voucher = {"value": 2000, "smallest_order": 1000}
    assert [voucher_value(voucher, x) for x in (999, 1000, 1999, 2000, 5000)] == [0, 1000, 1999, 2000, 2000]
    assert discount(10_000, 100_000, {"value": 500, "smallest_order": 0}) == 800
    assert discount(10_000, 20_000, {"value": 500, "smallest_order": 0}) == 500


def test_shipping():
    assert [shipping(x, 500) for x in (4999, 5000)] == [390, 0]
    assert [shipping(9000, x) for x in (20_000, 20_001)] == [0, 1900]
    assert shipping(9000, 500, True) == 600 and shipping(9000, 30_000, True) == 2500


def test_total():
    assert total({"lines": [line(5100)]}, 20_000) == {"goods": 5100, "discount": 153, "shipping": 390, "total": 5337, "points": 49}
    assert total({"lines": [line(1000, 3, 8000)]})["shipping"] == 1900
    assert total({"lines": [line(1500)], "voucher": {"value": 2000, "smallest_order": 0}, "island": True})["total"] == 990
    assert orders.weight({"lines": [line(1, 3, 100), line(1, 1, 50)]}) == 350


def test_refund():
    order = {"lines": [line(1000), line(1000), line(1000)], "voucher": {"value": 1000, "smallest_order": 0}}
    assert [refund(order, [x]) for x in (0, 1, 2)] == [666, 667, 667]
    assert refund(order, [0, 1, 2]) == 2390 and refund(order, [0, 0]) in (666, 1332)


def test_points():
    assert [points_for(99), points_for(199)] == [0, 1] and [worth(99), worth(250)] == [0, 800]
    today = date(2026, 6, 1)
    assert valid_points([(date(2025, 6, 1), 10), (date(2025, 5, 31), 100)], today) == 10
    assert valid_points([(date(2026, 1, 1), 50), (date(2025, 1, 1), -20)], today) == 30
    assert valid_points([(date(2026, 1, 1), -20)], today) == 0


def test_stock():
    stock = {"a": {"there": 5, "reserved": 0}, "b": {"there": 1, "reserved": 0}}
    assert not reserve(stock, {"a": 2, "b": 2}) and stock["a"]["reserved"] == 0
    assert not reserve(stock, {"c": 1}) and available(stock, "c") == 0 and reserve(stock, {"a": 5})
    release(stock, "a", 9)
    assert stock["a"] == {"there": 5, "reserved": 0}
    assert reserve(stock, {"a": 2})
    ship(stock, "a", 2)
    assert stock["a"] == {"there": 3, "reserved": 0}


def test_dates():
    assert add_workdays(date(2026, 6, 5), 1) == date(2026, 6, 8) and add_workdays(date(2026, 12, 24), 1) == date(2026, 12, 28)
    assert add_workdays(date(2025, 12, 24), 2) == date(2025, 12, 30)
    assert last_return_day(date(2026, 10, 31)) == date(2026, 11, 30) and last_return_day(date(2026, 11, 1)) == date(2027, 1, 31)
    assert last_return_day(date(2026, 12, 24)) == date(2027, 1, 31) and last_return_day(date(2026, 12, 25)) == date(2027, 1, 24)


def test_invoices():
    assert [tax_inside(119, 19), tax_inside(1000, 7), tax_inside(4999, 19)] == [19, 65, 798]
    assert tax_table([line(10), line(10), line(10), line(107, rate=7)]) == {19: 5, 7: 7}
    assert last_pay_day(date(2026, 6, 1), True) == date(2026, 7, 1)
    assert [reminder_fee(30_000, x) for x in (1, 2, 3)] == [0, 800, 1300]
