"""Each planted bug must really misbehave, and the clean files must really work."""
import importlib.util
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from agents import repo_watch

EVALS = Path(__file__).parent.parent / "evals"


def load(path):
    spec = importlib.util.spec_from_file_location(path.replace("/", "_"), EVALS / f"{path}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def at(hour, minute=0, day=1):
    return datetime(2026, 1, day, hour, minute)


@pytest.mark.parametrize("name", ["dev", "test"])
def test_answers_match_files(name):
    answers = json.loads((EVALS / f"answers/{name}.json").read_text())
    folder = next(p for p in (EVALS / name).iterdir() if p.is_dir())
    assert len(answers) == 10
    assert len({(a["path"], a["line"]) for a in answers}) == 10
    assert all((folder / a["path"]).is_file() for a in answers)


def test_dev_bugs(tmp_path, monkeypatch):
    slots, pricing, storage = (load(f"dev/bookings/{n}") for n in ("slots", "pricing", "storage"))
    reminders, stats = (load(f"dev/bookings/{n}") for n in ("reminders", "stats"))
    assert slots.overlaps(at(10), at(11), at(11), at(12))
    assert slots.day_slots(at(9), at(11), 60) == [at(9)]
    assert pricing.coupon_is_valid({"active": True, "expires": date(2026, 1, 1)}, date(2026, 6, 1))
    assert sum(pricing.split_bill(100, 3)) == 99
    data = tmp_path / "b.json"
    data.write_text('[{"id": 1}]')
    storage.add_booking(data, {"id": 2})
    assert json.loads(data.read_text()) == [{"id": 2}]
    monkeypatch.chdir(tmp_path)
    (tmp_path / "receipts").mkdir()
    assert "id" in storage.read_receipt("../b.json")
    assert reminders.needs_reminder(at(10, 30, day=3), at(10))
    cancelled = {"status": "cancelled"}
    assert reminders.drop_cancelled([dict(cancelled), dict(cancelled)]) == [cancelled]
    assert stats.service_counts([{"service": "cut"}]) == {"cut": 2}
    assert stats.this_month([{"date": date(2020, 1, 5)}], date(2026, 1, 5))


def test_test_bugs():
    loans, search, members = (load(f"test/library/{n}") for n in ("loans", "search", "members"))
    cache, importer = (load(f"test/library/{n}") for n in ("cache", "importer"))
    assert loans.late_fee(date(2026, 1, 10), date(2026, 1, 8)) < 0
    assert loans.can_borrow([1] * 5)
    assert search.sort_key("There") == "re"
    assert search.page_of([1, 2, 3], 1) == []
    assert members.can_edit_catalog({"role": "guest"})
    assert members.token_matches("", "secret")
    now = [0]
    box = cache.SummaryCache(ttl=10, clock=lambda: now[0])
    box.put("1", "en", "hello")
    assert box.get("1", "en") is None
    now[0] = 99
    assert box.get("1", "vi") == "hello"
    with pytest.raises(ValueError):
        importer.parse_row('"Eats, Shoots",Truss,2')
    assert importer.all_available([{"copies": 1}, {"copies": 0}])


def test_clean_files():
    phone, display = load("dev/bookings/phone"), load("dev/bookings/display")
    isbn, shelves = load("test/library/isbn"), load("test/library/shelves")
    assert phone.normalize("+1 (214) 555-0100") == "2145550100" and phone.normalize("123") is None
    assert (display.money(123456), display.duration(65), display.duration(5)) == ("$1,234.56", "1h 05m", "5m")
    assert isbn.is_valid_isbn13("978-0-306-40615-7") and not isbn.is_valid_isbn13("978-0-306-40615-8")
    assert shelves.group_by_shelf([{"shelf": "A", "title": "x"}, {"shelf": "A", "title": "y"}]) == {"A": ["x", "y"]}
    assert shelves.free_space(2, [1, 2, 3]) == 0


def test_eval_averages_and_saves(tmp_path, monkeypatch, capsys):
    import shutil

    import demo
    import main
    from core.llm import ScriptedLLM

    shutil.copytree(EVALS, tmp_path / "evals", ignore=shutil.ignore_patterns("results.md"))
    monkeypatch.setattr(main, "ROOT", tmp_path)

    def fake(args, script):
        llm = ScriptedLLM(demo.REPO_SCRIPT * 2)
        llm.model = "fake"
        return llm

    monkeypatch.setattr(main, "get_llm", fake)
    seen = []
    real_run = repo_watch.run
    monkeypatch.setattr(repo_watch, "run", lambda llm, root, **kw: seen.append(Path(root)) or real_run(llm, root, **kw))
    main.main(["eval", "--set", "mini", "--runs", "2", "--note", "baseline"])
    assert "| mini | fake | 2 | 1.00 | 0.40 | baseline |" in (tmp_path / "evals/results.md").read_text()
    assert len(seen) == 2 and not any(p.is_relative_to(tmp_path) for p in seen)
