def running_balance(entries):
    total = 0
    balances = []
    for entry in entries:
        total += entry["amount_cents"]
        balances.append(total)
    return balances


def totals_by_category(entries):
    totals = {}
    for entry in entries:
        cat = entry["category"]
        totals[cat] = totals.get(cat, 0) + entry["amount_cents"]
    return totals


def monthly_totals(entries):
    totals = {}
    for entry in entries:
        key = (entry["date"].year, entry["date"].month)
        totals[key] = totals.get(key, 0) + entry["amount_cents"]
    return totals
