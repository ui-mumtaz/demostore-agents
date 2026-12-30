"""The stock: {product: {"there": pieces in the building, "reserved": pieces for open orders}}."""


def available(stock, product):
    """Pieces that we can still sell. An unknown product has 0."""
    item = stock.get(product, {"there": 0, "reserved": 0})
    return item["there"] - item["reserved"]


def reserve(stock, wanted):
    """wanted: {product: count}. Reserve all products, or none of them. Return True if it worked."""
    if any(available(stock, product) < count for product, count in wanted.items()):
        return False
    for product, count in wanted.items():
        stock[product]["reserved"] += count
    return True


def release(stock, product, count):
    """An order was cancelled. There are never fewer than 0 reserved pieces."""
    stock[product]["reserved"] = max(0, stock[product]["reserved"] - count)


def ship(stock, product, count):
    """Pieces leave the building. They were reserved before."""
    stock[product]["there"] -= count
    release(stock, product, count)
