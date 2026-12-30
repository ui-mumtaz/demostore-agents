def stockChanges(before, after):
    result = {}
    for name in set(list(before.keys()) + list(after.keys())):
        diff = after.get(name, 0) - before.get(name, 0)
        if diff != 0:
            result[name] = "%+d" % diff
    return result
