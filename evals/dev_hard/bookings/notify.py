def next_waitlist_alert(queue, service):
    for index, entry in enumerate(queue):
        if entry["service"] == service:
            match = queue.pop(index)
            return {
                "to": match["phone"],
                "body": f"A spot for {service} just opened up.",
            }
    return None
