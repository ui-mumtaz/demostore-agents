def totalWeight(items):
    total = 0
    for i in range(len(items)):
        total = total + items[i]["grams"] * items[i].get("count", 1)
    return total

def weightText(grams):
    if grams < 1000:
        return "%d g" % grams
    return "%.1f kg" % (grams / 1000.0)
