def addToBasket(basket, product, count):
    new = dict(basket)
    new[product] = new.get(product, 0) + count
    if new[product] <= 0:
        del new[product]
    return new

def basketText(basket):
    parts = []
    for product in sorted(basket.keys()):
        parts.append("%dx %s" % (basket[product], product))
    return ", ".join(parts) or "empty"
