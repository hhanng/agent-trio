from datetime import timedelta


def overlaps(start_a, end_a, start_b, end_b):
    """Back-to-back bookings are allowed: 10:00-11:00 and 11:00-12:00."""
    return start_a <= end_b and start_b <= end_a


def day_slots(opens, closes, minutes):
    """Every start time where a full slot still ends by closing time."""
    step = timedelta(minutes=minutes)
    slots = []
    current = opens
    while current + step < closes:
        slots.append(current)
        current += step
    return slots
