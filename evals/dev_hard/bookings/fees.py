MIN_FEE_CENTS = 150


def service_fee(subtotal_cents, rate=0.05):
    if subtotal_cents <= 0:
        return 0
    return max(MIN_FEE_CENTS, round(subtotal_cents * rate))
