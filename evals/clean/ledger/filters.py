def in_date_range(entries, start, end):
    return [e for e in entries if start <= e["date"] <= end]


def by_category(entries, category):
    target = category.strip().lower()
    return [e for e in entries if e["category"] == target]


def by_tag(entries, tag):
    return [e for e in entries if tag in e.get("tags", ())]
