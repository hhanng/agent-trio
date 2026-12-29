from datetime import datetime, timezone

from mochi import bridge


def test_morning_routine_runs_once_per_dallas_day(tmp_path):
    state_file = tmp_path / "state.json"
    opened = []
    day1 = datetime(2026, 12, 29, 14, 0, tzinfo=timezone.utc)  # 08:00 Dallas
    day2 = datetime(2026, 12, 30, 14, 0, tzinfo=timezone.utc)  # next day Dallas

    assert bridge.run_morning_routine_if_needed(state_file=state_file, launcher=opened.append, now=day1) is True
    assert opened == list(bridge.MORNING_APPS)

    # Second click on the same Dallas day must NOT re-open morning apps
    opened.clear()
    assert bridge.run_morning_routine_if_needed(state_file=state_file, launcher=opened.append, now=day1) is False
    assert opened == []

    # Next Dallas day runs again
    assert bridge.run_morning_routine_if_needed(state_file=state_file, launcher=opened.append, now=day2) is True
    assert opened == list(bridge.MORNING_APPS)


def test_bridge_status_fields():
    st = bridge.status()
    assert st["name"] == "Mochi"
    assert "awake" in st and "mark_lviii_cloned" in st
