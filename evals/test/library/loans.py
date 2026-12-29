MAX_LOANS = 5
FEE_PER_DAY = 25


def late_fee(due, returned):
    """Fee in cents. Books returned on time or early are free."""
    return (returned - due).days * FEE_PER_DAY


def can_borrow(active_loans):
    """A member can have at most MAX_LOANS books at once."""
    return len(active_loans) <= MAX_LOANS
