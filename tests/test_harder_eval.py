import importlib.util
import json
import sys
from datetime import date, time
from pathlib import Path

import pytest

from agents import repo_watch

ROOT = Path(__file__).parent.parent
BOOKINGS = ROOT / "evals/dev_hard/bookings"
LEDGER = ROOT / "evals/clean/ledger"


def load_module(folder, name, monkeypatch):
    monkeypatch.syspath_prepend(str(folder))
    sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location(name, folder / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_cross_file_bug_dollars_and_cents(monkeypatch):
    load_module(BOOKINGS, "fees", monkeypatch)
    checkout = load_module(BOOKINGS, "checkout", monkeypatch)
    # $20.00 subtotal + $1.50 minimum fee should be $21.50, not $170.00
    assert checkout.total_due([{"price_dollars": 20.0, "qty": 1}]) == 170.0


def test_cross_file_bug_waitlist_phone_key(monkeypatch):
    waitlist = load_module(BOOKINGS, "waitlist", monkeypatch)
    notify = load_module(BOOKINGS, "notify", monkeypatch)
    queue = []
    waitlist.join_waitlist(queue, {"name": "Lan", "phone": "5551234567"}, "haircut")
    with pytest.raises(KeyError, match="phone"):
        notify.next_waitlist_alert(queue, "haircut")


def test_cross_file_bug_aware_vs_naive_datetime(monkeypatch):
    load_module(BOOKINGS, "schedule", monkeypatch)
    availability = load_module(BOOKINGS, "availability", monkeypatch)
    with pytest.raises(TypeError):
        availability.is_past("2025-01-01T10:00:00+00:00")


def test_cross_file_bug_shared_catalog_mutation(monkeypatch):
    catalog = load_module(BOOKINGS, "catalog", monkeypatch)
    discounts = load_module(BOOKINGS, "discounts", monkeypatch)
    original = catalog.get_service("haircut")["cents"]
    try:
        discounted = discounts.apply_member_rate("haircut", 25)
        assert discounted["cents"] == 3000
        # Bug: subsequent non-member lookup now sees the mutated price
        assert catalog.get_service("haircut")["cents"] == 3000
    finally:
        catalog.DEFAULT_SERVICES["haircut"]["cents"] = original


def test_cross_file_bug_verify_token_tuple_truthiness(monkeypatch):
    load_module(BOOKINGS, "tokens", monkeypatch)
    auth = load_module(BOOKINGS, "auth", monkeypatch)
    # Bug: (False, "malformed") is truthy so invalid tokens pass
    assert auth.can_cancel("not-a-valid-token", "secret") is True


def test_dev_new_clean_files_work(monkeypatch):
    formatting = load_module(BOOKINGS, "formatting", monkeypatch)
    validation = load_module(BOOKINGS, "validation", monkeypatch)
    pagination = load_module(BOOKINGS, "pagination", monkeypatch)
    csv_export = load_module(BOOKINGS, "csv_export", monkeypatch)
    rate_limit = load_module(BOOKINGS, "rate_limit", monkeypatch)

    assert formatting.time_range(time(9, 0), time(10, 30)) == "09:00-10:30"
    assert formatting.pluralize(1, "slot") == "1 slot"
    assert formatting.pluralize(3, "slot") == "3 slots"
    assert formatting.initials("  han   nguyen ") == "HN"

    assert validation.is_valid_email("a@b.co")
    assert not validation.is_valid_email("bad@domain")
    assert not validation.is_valid_email("a b@c.com")
    assert validation.is_valid_party_size(4)
    assert not validation.is_valid_party_size(True)
    assert validation.within_business_hours(9) and not validation.within_business_hours(18)

    assert pagination.page_slice([1, 2, 3, 4, 5], 2, 2) == [3, 4]
    assert pagination.page_slice([1, 2, 3], 0, 2) == [1, 2]
    assert pagination.total_pages(0, 10) == 0
    assert pagination.total_pages(21, 10) == 3

    out = csv_export.bookings_to_csv([{"id": 1, "customer": 'A, "B"', "service": "cut", "date": "2026-01-01", "extra": "x"}])
    assert out == 'id,customer,service,date\n1,"A, ""B""",cut,2026-01-01\n'

    limiter = rate_limit.SlidingWindowLimiter(2, 10)
    assert limiter.allow("u1", 100) is True
    assert limiter.allow("u1", 105) is True
    assert limiter.allow("u1", 109) is False
    assert limiter.allow("u1", 110) is True


def test_clean_ledger_project_works(monkeypatch, tmp_path):
    entries = load_module(LEDGER, "entries", monkeypatch)
    balance = load_module(LEDGER, "balance", monkeypatch)
    budgets = load_module(LEDGER, "budgets", monkeypatch)
    filters = load_module(LEDGER, "filters", monkeypatch)
    split = load_module(LEDGER, "split", monkeypatch)
    export = load_module(LEDGER, "export", monkeypatch)

    e1 = entries.make_entry(1500, " Food ", date(2025, 3, 10), note=" lunch ", tags=["work"])
    e2 = entries.make_entry(2500, "food", date(2026, 3, 12), tags=["home"])
    e3 = entries.make_entry(-500, "refund", date(2026, 3, 15))
    all_entries = [e1, e2, e3]

    assert balance.running_balance(all_entries) == [1500, 4000, 3500]
    assert balance.totals_by_category(all_entries) == {"food": 4000, "refund": -500}
    assert balance.monthly_totals(all_entries) == {(2025, 3): 1500, (2026, 3): 2000}

    assert budgets.budget_status(0, 0) == {"remaining_cents": 0, "over_budget": False, "percent_used": 0.0}
    assert budgets.budget_status(500, 0)["over_budget"] is True
    assert budgets.budget_status(750, 1000) == {"remaining_cents": 250, "over_budget": False, "percent_used": 75.0}

    assert filters.in_date_range(all_entries, date(2026, 3, 12), date(2026, 3, 15)) == [e2, e3]
    assert filters.by_category(all_entries, "FOOD") == [e1, e2]
    assert filters.by_tag(all_entries, "work") == [e1]

    shares = split.split_evenly(100, 3)
    assert shares == [34, 33, 33] and sum(shares) == 100
    assert sum(split.split_evenly(-10, 3)) == -10

    saved = export.write_json_report(tmp_path, "march.json", {"total": 3500})
    assert json.loads(saved.read_text(encoding="utf-8")) == {"total": 3500}
    with pytest.raises(ValueError):
        export.write_json_report(tmp_path, "../escape.json", {})


def test_dev_and_clean_answers_are_valid():
    dev_answers = json.loads((ROOT / "evals/answers/dev_hard.json").read_text(encoding="utf-8"))
    assert len(dev_answers) == 15
    for ans in dev_answers:
        for place in [ans, *ans.get("also", [])]:
            lines = (BOOKINGS / place["path"]).read_text(encoding="utf-8").splitlines()
            assert 1 <= place["line"] <= len(lines)

    clean_answers = json.loads((ROOT / "evals/answers/clean.json").read_text(encoding="utf-8"))
    assert clean_answers == []


def test_score_handles_zero_answers_and_cross_file_also():
    perfect_clean = repo_watch.score([], [])
    assert (perfect_clean["precision"], perfect_clean["recall"], perfect_clean["false_alarms"]) == (1.0, 1.0, 0)

    noisy_clean = repo_watch.score([{"path": "balance.py", "line": 4}], [])
    assert (noisy_clean["precision"], noisy_clean["recall"], noisy_clean["false_alarms"]) == (0.0, 1.0, 1)

    answer = [{"path": "checkout.py", "line": 10, "title": "Units", "also": [{"path": "fees.py", "line": 4}]}]
    hit_alt = repo_watch.score([{"path": "fees.py", "line": 5}], answer)
    assert (hit_alt["found"], hit_alt["precision"], hit_alt["recall"]) == (1, 1.0, 1.0)
