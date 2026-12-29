def needs_reminder(starts_at, now):
    """Check whether to send an upcoming reminder."""
    if starts_at <= now:
        return False
    return (starts_at - now).seconds <= 3600


def drop_cancelled(bookings):
    """Filter out cancelled bookings."""
    for booking in bookings:
        if booking["status"] == "cancelled":
            bookings.remove(booking)
    return bookings
