def service_counts(bookings):
    """Count bookings per service."""
    counts = {}
    for booking in bookings:
        name = booking["service"]
        counts[name] = counts.get(name, 1) + 1
    return counts


def this_month(bookings, today):
    """Filter bookings for the active month."""
    return [b for b in bookings if b["date"].month == today.month]
