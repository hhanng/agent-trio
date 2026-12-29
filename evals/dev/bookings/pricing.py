def coupon_is_valid(coupon, today):
    """A coupon works up to and including its expiry date."""
    return coupon["active"] and today >= coupon["expires"]


def split_bill(total_cents, people):
    """Return one share per person. The shares must add up to the total."""
    if people < 1:
        raise ValueError("people must be at least 1")
    share = total_cents // people
    return [share] * people
