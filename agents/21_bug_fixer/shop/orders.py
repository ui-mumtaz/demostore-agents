"""The total of an order."""
from discounts import discount
from money import share
from points import points_for
from shipping import shipping


def goods_price(order):
    return sum(line["price"] * line["count"] for line in order["lines"])


def weight(order):
    """The weight of all pieces in grams."""
    return sum(line["grams"] * line["count"] for line in order["lines"])


def total(order, spent=0):
    """Return goods, discount, shipping, total and points. Points are for the goods after the discount, not for shipping."""
    goods = goods_price(order)
    off = discount(goods, spent, order.get("voucher"))
    delivery = shipping(goods - off, weight(order), order.get("island", False))
    return {"goods": goods, "discount": off, "shipping": delivery,
            "total": goods - off + delivery, "points": points_for(goods - off)}


def refund(order, returned, spent=0):
    """Return the money back for some lines of an order, given by their places.

    The discount is split over the lines by their price. The shipping is paid back only if everything comes back."""
    result = total(order, spent)
    prices = [line["price"] * line["count"] for line in order["lines"]]
    parts = share(result["discount"], prices)
    money = sum(prices[place] - parts[place] for place in returned)
    if len(set(returned)) == len(prices):
        money += result["shipping"]
    return money
