"""Sizes and prices of parcels. All sizes in centimetres, weights in grams, prices in cents."""


def size_weight(length, width, height):
    """Big and light parcels cost more: 5000 cubic centimetres count like one kilogram. Return grams."""
    return length * width * height * 1000 // 5000


def price(grams, length, width, height):
    """The higher weight counts, real or by size. Up to 2 kg 390, up to 10 kg 690, up to 30 kg 1290.

    More than 30 kg, or a side of more than 120 cm: None, we do not send it."""
    weight = max(grams, size_weight(length, width, height))
    if weight > 30_000 or max(length, width, height) > 120:
        return None
    if weight <= 2_000:
        return 390
    if weight <= 10_000:
        return 690
    return 1290


def pack(items, limit):
    """Put items (their grams) into boxes, in the given order. A new box starts if the next item does not fit."""
    boxes = []
    for item in items:
        if boxes and sum(boxes[-1]) + item <= limit:
            boxes[-1].append(item)
        else:
            boxes.append([item])
    return boxes
