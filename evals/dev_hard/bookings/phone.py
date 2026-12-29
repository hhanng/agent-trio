def normalize(phone):
    """Return a 10-digit US number, or None if it is not valid."""
    digits = "".join(c for c in phone if c in "0123456789")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits if len(digits) == 10 else None
