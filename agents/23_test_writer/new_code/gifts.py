"""Gift cards: {code: cents that are left}."""


def add_card(cards, code, cents):
    """Codes are saved in capital letters, without spaces around them. A known code gets the money on top."""
    code = code.strip().upper()
    cards[code] = cards.get(code, 0) + cents


def pay(cards, code, price):
    """Pay with a card. Return what the customer still has to pay. An empty card is removed. An unknown card pays nothing."""
    code = code.strip().upper()
    left = cards.get(code, 0)
    used = min(left, price)
    if used == left:
        cards.pop(code, None)
    else:
        cards[code] = left - used
    return price - used


def total_left(cards, smallest=0):
    """The sum of all cards that have at least the smallest value."""
    return sum(cents for cents in cards.values() if cents >= smallest)
