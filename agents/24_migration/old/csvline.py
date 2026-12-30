def toLine(values):
    out = []
    for value in values:
        text = "" if value == None else str(value)
        if ";" in text or '"' in text:
            text = '"%s"' % text.replace('"', '""')
        out.append(text)
    return ";".join(out)
