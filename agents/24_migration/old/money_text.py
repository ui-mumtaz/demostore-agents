def moneyText(cents, sign="EUR"):
    minus = "-" if cents < 0 else ""
    cents = abs(cents)
    euros = "{:,}".format(cents // 100)
    return "%s%s.%02d %s" % (minus, euros, cents % 100, sign)
