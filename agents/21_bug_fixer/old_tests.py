from datetime import date

from dates import add_workdays, last_return_day
from discounts import discount, member_rate
from invoices import last_pay_day, reminder_fee, tax_inside, text
from money import euros, percent, share
from orders import refund, total
from points import points_for, valid_points, worth
from shipping import shipping
from stock import available, release, reserve, ship

LAMP = {"price": 3000, "count": 1, "grams": 900}


def test_money():
    assert percent(1000, 3) == 30
    assert share(1000, [1, 1]) == [500, 500]
    assert euros(1250) == "12.50"


def test_discounts():
    assert member_rate(0) == 0 and member_rate(60_000) == 5
    assert discount(10_000, 60_000) == 500
    assert discount(10_000, 0, {"value": 1000, "smallest_order": 5000}) == 1000


def test_shipping():
    assert shipping(2000, 500) == 390
    assert shipping(9000, 500) == 0
    assert shipping(2000, 500, island=True) == 990


def test_order():
    result = total({"lines": [LAMP]})
    assert result["total"] == 3390 and result["shipping"] == 390


def test_refund():
    order = {"lines": [LAMP, {"price": 2000, "count": 1, "grams": 400}]}
    assert refund(order, [0]) == 3000


def test_points():
    assert points_for(2000) == 20
    assert worth(200) == 800
    assert valid_points([(date(2026, 5, 1), 50)], date(2026, 6, 1)) == 50


def test_stock():
    stock = {"lamp": {"there": 5, "reserved": 0}}
    assert reserve(stock, {"lamp": 2}) and available(stock, "lamp") == 3
    release(stock, "lamp", 1)
    ship(stock, "lamp", 1)
    assert stock == {"lamp": {"there": 4, "reserved": 0}}


def test_dates():
    assert add_workdays(date(2026, 6, 1), 2) == date(2026, 6, 3)
    assert last_return_day(date(2026, 6, 1)) == date(2026, 7, 1)


def test_invoices():
    assert tax_inside(0, 19) == 0
    assert last_pay_day(date(2026, 6, 1)) == date(2026, 6, 15)
    assert reminder_fee(10_000, 1) == 0
    assert text("R-1", [LAMP]) == "Invoice R-1: 30.00 euros"
