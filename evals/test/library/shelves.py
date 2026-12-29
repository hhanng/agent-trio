def group_by_shelf(books):
    """Map each shelf name to its book titles, in the original order."""
    shelves = {}
    for book in books:
        shelves.setdefault(book["shelf"], []).append(book["title"])
    return shelves


def free_space(capacity, books):
    """Free places left on a shelf, never below zero."""
    return max(0, capacity - len(books))
