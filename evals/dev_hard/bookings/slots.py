from datetime import timedelta


def overlaps(start_a, end_a, start_b, end_b):
    """Check whether two bookings overlap."""
    return start_a <= end_b and start_b <= end_a


def day_slots(opens, closes, minutes):
    """Build booking start times for a day."""
    step = timedelta(minutes=minutes)
    slots = []
    current = opens
    while current + step < closes:
        slots.append(current)
        current += step
    return slots
