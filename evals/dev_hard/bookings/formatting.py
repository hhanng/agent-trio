def time_range(start, end):
    return f"{start:%H:%M}-{end:%H:%M}"


def pluralize(count, singular, plural=None):
    word = singular if count == 1 else (plural or f"{singular}s")
    return f"{count} {word}"


def initials(name):
    return "".join(part[0].upper() for part in name.split() if part)
