def seatPlan(guests, tableSize):
    tables = []
    while guests > 0:
        now = min(guests, tableSize)
        tables.append(now)
        guests -= now
    if len(tables) > 1 and tables[-1] == 1:
        tables[-2] -= 1
        tables[-1] += 1
    return tables
