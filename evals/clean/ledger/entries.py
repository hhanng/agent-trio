def make_entry(amount_cents, category, when, note="", tags=()):
    if not isinstance(amount_cents, int) or isinstance(amount_cents, bool):
        raise TypeError("amount_cents must be an int")
    clean_category = category.strip().lower()
    if not clean_category:
        raise ValueError("category cannot be empty")
    return {
        "amount_cents": amount_cents,
        "category": clean_category,
        "date": when,
        "note": note.strip(),
        "tags": tuple(tags),
    }
