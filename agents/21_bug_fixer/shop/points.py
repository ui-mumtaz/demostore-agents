"""Club points."""
VALID_DAYS = 365


def points_for(goods):
    """One point for every full euro."""
    return goods // 100


def worth(points):
    """100 points are worth 4 euros. Only full hundreds count. Return cents."""
    return points // 100 * 400


def valid_points(entries, today):
    """entries: (date, points). Points can be used for 365 days, the last day included. Used points are negative.

    Used points always count, also if they are old."""
    return max(0, sum(points for day, points in entries if points < 0 or (today - day).days <= VALID_DAYS))
