from fees import service_fee


def subtotal_dollars(items):
    return round(sum(item["price_dollars"] * item.get("qty", 1) for item in items), 2)


def total_due(items):
    sub = subtotal_dollars(items)
    fee = service_fee(sub)
    return round(sub + fee, 2)
