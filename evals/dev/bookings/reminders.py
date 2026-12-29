def needs_reminder(starts_at, now):
    """True when the booking starts within the next hour."""
    if starts_at <= now:
        return False
    return (starts_at - now).seconds <= 3600


def drop_cancelled(bookings):
    """Remove cancelled bookings from the list in place."""
    for booking in bookings:
        if booking["status"] == "cancelled":
            bookings.remove(booking)
    return bookings
