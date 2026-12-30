def averageStars(stars):
    if len(stars) == 0:
        return None
    return round(sum(stars) / float(len(stars)), 1)

def starText(stars):
    average = averageStars(stars)
    if average == None:
        return "no stars yet"
    return "%s of 5 (%d reviews)" % (average, len(stars))
