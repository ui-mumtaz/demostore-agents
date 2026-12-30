def greetCustomer(firstName, hour):
    if hour < 12:
        part = "Good morning"
    elif hour < 18:
        part = "Good afternoon"
    else:
        part = "Good evening"
    return "{}, {}!".format(part, firstName or "dear customer")
