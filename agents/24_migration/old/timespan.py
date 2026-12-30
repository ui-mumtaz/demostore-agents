def minutesText(minutes):
    hours = minutes // 60
    rest = minutes % 60
    if hours == 0:
        return "%d min" % rest
    if rest == 0:
        return "%d h" % hours
    return "%d h %02d min" % (hours, rest)

def overlap(startA, endA, startB, endB):
    return max(0, min(endA, endB) - max(startA, startB))
