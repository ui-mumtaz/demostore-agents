def findProducts(products, words, limit=3):
    found = []
    for product in products:
        points = 0
        for word in words.lower().split():
            if word in product.lower():
                points += 1
        if points > 0:
            found.append((-points, product))
    found.sort()
    return [product for (points, product) in found][:limit]
