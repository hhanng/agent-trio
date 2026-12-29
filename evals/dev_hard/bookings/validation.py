def is_valid_email(text):
    value = text.strip()
    if not value or any(ch.isspace() for ch in value) or value.count("@") != 1:
        return False
    local, domain = value.split("@", 1)
    if not local or "." not in domain:
        return False
    labels = domain.split(".")
    return all(labels)


def is_valid_party_size(size, max_size=12):
    return isinstance(size, int) and not isinstance(size, bool) and 1 <= size <= max_size


def within_business_hours(hour, open_hour=9, close_hour=18):
    return open_hour <= hour < close_hour
