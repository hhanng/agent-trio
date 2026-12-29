from datetime import datetime, timezone


def parse_booking_time(iso_text):
    dt = datetime.fromisoformat(iso_text)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
