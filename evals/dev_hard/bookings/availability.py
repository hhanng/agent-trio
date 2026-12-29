from datetime import datetime

from schedule import parse_booking_time


def is_past(iso_text):
    booked_at = parse_booking_time(iso_text)
    return booked_at < datetime.now()
