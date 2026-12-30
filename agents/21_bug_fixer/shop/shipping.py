"""The price of a delivery."""
FREE_FROM = 5_000    # cents, for the goods after the discount
NORMAL = 390
HEAVY = 1_900        # for parcels of more than 20 kilograms. Heavy parcels are never free.
ISLAND = 600         # always extra, also if the delivery is free
HEAVY_ABOVE = 20_000  # grams


def is_heavy(grams):
    return grams > HEAVY_ABOVE


def shipping(goods, grams, island=False):
    """Return the price in cents. goods: the price of the goods after the discount."""
    if is_heavy(grams):
        price = HEAVY
    elif goods >= FREE_FROM:
        price = 0
    else:
        price = NORMAL
    return price + (ISLAND if island else 0)
