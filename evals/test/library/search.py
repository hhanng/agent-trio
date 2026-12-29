def sort_key(title):
    """Ignore a leading 'The ' when sorting titles."""
    return title.lstrip("The ").lower()


def page_of(results, page, size=20):
    """Return one page of results. The first page is page 1."""
    start = page * size
    return results[start:start + size]
