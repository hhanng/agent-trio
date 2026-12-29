def is_valid_isbn13(text):
    """Check the length and check digit of an ISBN-13."""
    digits = [int(c) for c in text if c in "0123456789"]
    if len(digits) != 13:
        return False
    total = sum(d * (3 if i % 2 else 1) for i, d in enumerate(digits))
    return total % 10 == 0
