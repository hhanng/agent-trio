def split_evenly(total_cents, people):
    if people < 1:
        raise ValueError("people must be at least 1")
    base, remainder = divmod(total_cents, people)
    return [base + (1 if i < remainder else 0) for i in range(people)]
