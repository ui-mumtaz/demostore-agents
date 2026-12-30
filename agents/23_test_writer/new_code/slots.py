"""Delivery times. A slot is two hours long and has places for some vans."""


def slot_name(hour):
    """8 becomes 08-10. Slots start at even hours, so 9 belongs to the slot 08-10, too."""
    start = hour - hour % 2
    return f"{start:02d}-{start + 2:02d}"


def free_slots(booked, vans):
    """booked: {start hour: count}. Slots start at 8, 10, 12, 14, 16 and 18. Return the hours with a free van."""
    return [hour for hour in range(8, 20, 2) if booked.get(hour, 0) < vans]


def best_slot(booked, vans, wish):
    """The free slot that is nearest to the wish. If two are equally near, the earlier one. No free slot: None."""
    free = free_slots(booked, vans)
    if not free:
        return None
    return min(free, key=lambda hour: (abs(hour - wish), hour))
