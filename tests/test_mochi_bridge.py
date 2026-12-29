import http.client
import json
import threading
from datetime import datetime, timezone

from mochi import bridge, webhook


def test_morning_routine_runs_once_per_dallas_day(tmp_path):
    state_file = tmp_path / "state.json"
    opened = []
    day1 = datetime(2026, 12, 29, 14, 0, tzinfo=timezone.utc)  # 08:00 Dallas
    day2 = datetime(2026, 12, 30, 14, 0, tzinfo=timezone.utc)  # next day Dallas

    assert bridge.run_morning_routine_if_needed(state_file=state_file, launcher=opened.append, now=day1) is True
    assert opened == list(bridge.MORNING_APPS)

    opened.clear()
    assert bridge.run_morning_routine_if_needed(state_file=state_file, launcher=opened.append, now=day1) is False
    assert opened == []

    assert bridge.run_morning_routine_if_needed(state_file=state_file, launcher=opened.append, now=day2) is True
    assert opened == list(bridge.MORNING_APPS)


def test_phase5_router_splits_openjarvis_and_mark_lviii():
    assert bridge.route("Mochi, give me my morning briefing") == "openjarvis"
    assert bridge.route("Check my gmail inbox and calendar") == "openjarvis"
    assert bridge.route("Remember what we talked about yesterday") == "openjarvis"
    assert bridge.route("Open Spotify and turn volume up") == "mark_lviii"
    assert bridge.route("Snap Chrome to the left") == "mark_lviii"


def test_bridge_status_fields():
    st = bridge.status()
    assert st["name"] == "Mochi"
    assert "awake" in st and "mark_lviii_cloned" in st and "openjarvis_ready" in st


def test_phase7_hardware_webhook_auth_and_wake():
    woken = []
    srv = webhook.WebhookServer("127.0.0.1", 0, token="secret-lan-tok", on_wake=lambda p: woken.append(p) or {"awake": True})
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
        conn.request("GET", "/health")
        r = conn.getresponse()
        assert r.status == 200 and json.loads(r.read())["assistant"] == "Mochi"

        # Missing token -> 401
        conn.request("POST", "/wake", json.dumps({"source": "arduino-sentry"}))
        assert conn.getresponse().status == 401
        assert not woken

        # Valid Bearer token -> 200 and triggers wake
        conn.request(
            "POST",
            "/wake",
            json.dumps({"source": "arduino-sentry", "event": "person_detected"}),
            {"Authorization": "Bearer secret-lan-tok"},
        )
        r2 = conn.getresponse()
        assert r2.status == 200
        assert json.loads(r2.read())["source"] == "arduino-sentry"
        assert len(woken) == 1
    finally:
        srv.shutdown()
