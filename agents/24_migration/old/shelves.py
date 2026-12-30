def shelfFor(productNumber):
    row = productNumber // 100
    place = productNumber % 100
    return "%s-%02d" % (chr(65 + row), place)

def sortByShelf(products):
    result = list(products)
    result.sort(key=lambda p: (p[1] // 100, -(p[1] % 100)))
    return [p[0] for p in result]
