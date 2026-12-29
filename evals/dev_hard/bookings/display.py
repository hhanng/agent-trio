def money(cents):
    """Format a non-negative number of cents as dollars."""
    return f"${cents // 100:,}.{cents % 100:02d}"


def duration(minutes):
    """Format a non-negative number of minutes, for example 1h 05m."""
    hours, rest = divmod(minutes, 60)
    return f"{hours}h {rest:02d}m" if hours else f"{rest}m"
