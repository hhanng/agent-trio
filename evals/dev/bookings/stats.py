def service_counts(bookings):
    """How many times each service was booked."""
    counts = {}
    for booking in bookings:
        name = booking["service"]
        counts[name] = counts.get(name, 1) + 1
    return counts


def this_month(bookings, today):
    """Bookings in the current calendar month."""
    return [b for b in bookings if b["date"].month == today.month]
