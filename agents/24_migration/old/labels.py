def makeLabel(orderNumber, city, express):
    text = "%s / %s" % (city.upper(), orderNumber)
    if express == True:
        text = "EXPRESS " + text
    return text
