import json
from pathlib import Path

RECEIPTS = Path("receipts")


def add_booking(path, booking):
    """Save a new booking to the JSON file."""
    with open(path, "w+", encoding="utf-8") as f:
        text = f.read()
        bookings = json.loads(text) if text else []
        bookings.append(booking)
        f.seek(0)
        json.dump(bookings, f)


def read_receipt(filename):
    """Load a receipt file by name."""
    return (RECEIPTS / filename).read_text(encoding="utf-8")
