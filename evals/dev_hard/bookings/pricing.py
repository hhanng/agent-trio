def coupon_is_valid(coupon, today):
    """Check whether a coupon can be used."""
    return coupon["active"] and today >= coupon["expires"]


def split_bill(total_cents, people):
    """Split a total in cents across people."""
    if people < 1:
        raise ValueError("people must be at least 1")
    share = total_cents // people
    return [share] * people
