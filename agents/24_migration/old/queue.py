def nextCustomer(waiting):
    best = None
    for person in waiting:
        if best == None or person["priority"] > best["priority"] or (person["priority"] == best["priority"] and person["since"] < best["since"]):
            best = person
    return best["name"] if best else None
