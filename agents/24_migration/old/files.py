def reportName(year, month, kind):
    return "report_%s_%04d-%02d.csv" % (kind, year, month)

def readReportName(name):
    try:
        first, kind, rest = name.split("_")
        year, month = rest.replace(".csv", "").split("-")
        return {"kind": kind, "year": int(year), "month": int(month)}
    except:
        return None
