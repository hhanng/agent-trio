def page_slice(items, page, page_size):
    if page_size < 1:
        raise ValueError("page_size must be at least 1")
    current = max(1, page)
    start = (current - 1) * page_size
    return items[start : start + page_size]


def total_pages(total_items, page_size):
    if page_size < 1:
        raise ValueError("page_size must be at least 1")
    if total_items <= 0:
        return 0
    return (total_items + page_size - 1) // page_size
