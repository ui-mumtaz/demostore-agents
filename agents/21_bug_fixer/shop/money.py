"""All amounts are whole cents, so 12.50 euros is 1250."""


def percent(cents, rate):
    """Return rate percent of an amount. Half a cent is always rounded up: 2.5 cents become 3."""
    return (cents * rate + 50) // 100


def share(total, weights):
    """Split a total by weights. The parts together are always exactly the total.

    Cents that are left over go to the first parts, one cent each."""
    parts = [total * weight // sum(weights) for weight in weights]
    for place in range(total - sum(parts)):
        parts[place] += 1
    return parts


def euros(cents):
    """Return a text such as 12.50 or -0.05."""
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"
