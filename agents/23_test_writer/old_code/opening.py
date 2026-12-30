"""Opening hours of the shop: Monday to Friday 9 to 18, Saturday 10 to 14, Sunday closed."""
from datetime import datetime, timedelta

HOURS = {0: (9, 18), 1: (9, 18), 2: (9, 18), 3: (9, 18), 4: (9, 18), 5: (10, 14)}


def is_open(moment=None):
    """At 9:00 the shop is open, at 18:00 it is closed. Without a moment, the time of now counts."""
    moment = moment or datetime.now()
    start, end = HOURS.get(moment.weekday(), (0, 0))
    return start <= moment.hour < end


def next_opening(moment):
    """Return when the shop opens the next time. If it is open now, return the moment itself."""
    if is_open(moment):
        return moment
    for days in range(8):
        day = moment + timedelta(days=days)
        if day.weekday() in HOURS:
            start = day.replace(hour=HOURS[day.weekday()][0], minute=0, second=0, microsecond=0)
            if start > moment:
                return start
    return None


def hours_in_week():
    """All opening hours of one week."""
    return sum(end - start for start, end in HOURS.values())
