"""Dates for deliveries and returns."""
from datetime import date, timedelta


def add_workdays(day, count):
    """Go forward by some workdays. Saturday, Sunday and the days in HOLIDAYS are not workdays."""
    while count > 0:
        day += timedelta(days=1)
        if day.weekday() < 5 and (day.month, day.day) not in HOLIDAYS:
            count -= 1
    return day


HOLIDAYS = {(1, 1), (5, 1), (12, 25), (12, 26)}


def last_return_day(delivered):
    """30 days after the delivery. Goods delivered from 1 November to 24 December: 31 January, if that is later."""
    normal = delivered + timedelta(days=30)
    if date(delivered.year, 11, 1) <= delivered <= date(delivered.year, 12, 24):
        return max(normal, date(delivered.year + 1, 1, 31))
    return normal
