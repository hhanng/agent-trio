from datetime import datetime, timezone


def join_waitlist(queue, customer, service):
    entry = {
        "customer_phone": customer["phone"],
        "customer_name": customer["name"],
        "service": service,
        "joined_at": datetime.now(timezone.utc).isoformat(),
    }
    queue.append(entry)
    return entry
