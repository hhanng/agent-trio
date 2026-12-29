def budget_status(spent_cents, limit_cents):
    if spent_cents < 0 or limit_cents < 0:
        raise ValueError("spent_cents and limit_cents must be non-negative")
    if limit_cents == 0:
        percent = 100.0 if spent_cents > 0 else 0.0
    else:
        percent = round((spent_cents / limit_cents) * 100, 1)
    return {
        "remaining_cents": limit_cents - spent_cents,
        "over_budget": spent_cents > limit_cents,
        "percent_used": percent,
    }
