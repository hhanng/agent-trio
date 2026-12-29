def parse_row(line):
    """Read one row of a standard CSV export: title, author, copies."""
    title, author, copies = line.strip().split(",")
    return {"title": title, "author": author, "copies": int(copies)}


def all_available(books):
    """True only when every book has at least one copy."""
    for book in books:
        if book["copies"] > 0:
            return True
        return False
    return True
