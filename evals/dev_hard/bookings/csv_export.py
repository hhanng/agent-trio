import csv
import io

COLUMNS = ["id", "customer", "service", "date"]


def bookings_to_csv(bookings):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for booking in bookings:
        writer.writerow(booking)
    return buf.getvalue()
