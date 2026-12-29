import http.client
import json
import threading

import pytest

from agents import imessage_bridge
from app import server as srv
from app.jobs import Jobs
from core.llm import ScriptedLLM

quiet = lambda *_: None


def test_draft_create_requires_voice_get_profile_first():
    calls = []
    client = imessage_bridge.IMessageHubClient(call_fn=lambda a, p: calls.append((a, p)) or {"ok": True})
    with pytest.raises(ValueError, match="voice_get_profile"):
        client.draft_create("+15551234567", "hey")
    assert not calls

    client.voice_get_profile("Minh")
    res = client.draft_create("+15551234567", "hey minh", recipient_name="Minh", reason="reply")
    assert res == {"ok": True}
    assert [a for a, _ in calls] == ["voice_get_profile", "draft_create"]


def test_two_phase_send_agent_loop():
    calls = []

    def fake_rpc(action, params):
        calls.append((action, params))
        if action == "imsg_list_chats":
            return {"chats": [{"handle": "+15551234567", "name": "Minh"}]}
        if action == "voice_get_profile":
            return {"voice_guide": "casual vietglish", "contact_specific_sent_examples": ["yo minh"]}
        if action == "draft_create":
            return {"draft_id": "d-1", "status": "pending"}
        if action == "draft_request_send":
            return {"status": "queued_for_approval", "draft_id": "d-1"}
        return {}

    script = [
        [("imsg_list_chats", {"query": "Minh", "include_previews": False})],
        [("voice_get_profile", {"contact": "Minh"})],
        [("draft_create", {"recipient_handle": "+15551234567", "body": "yo minh ranh ko", "recipient_name": "Minh", "reason": "check in"})],
        [("draft_request_send", {"draft_id": "d-1"})],
        "Draft queued safely for Minh.",
    ]
    _, result = imessage_bridge.run(ScriptedLLM(script), "Text Minh asking if free", log=quiet, call_fn=fake_rpc)
    assert result.stopped == "done"
    assert [a for a, _ in calls] == ["imsg_list_chats", "voice_get_profile", "draft_create", "draft_request_send"]
    assert calls[0][1]["include_previews"] is False


def test_imessage_endpoints_on_app_server(monkeypatch, tmp_path):
    monkeypatch.setattr(
        imessage_bridge,
        "dashboard_status",
        lambda: {"online": True, "chat_db_readable": True, "pending_drafts": 2, "new_triage_events": 1, "inbox_url": "http://127.0.0.1:8765/", "error": ""},
    )
    monkeypatch.setattr(imessage_bridge, "rebuild_voice_twin", lambda: {"rebuilt": True})

    s = srv.App(0, Jobs(lambda: ScriptedLLM([]), headless=True, reports=tmp_path))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5)
        host = f"127.0.0.1:{s.server_port}"

        # Unauthorized status check -> 403
        conn.request("GET", "/imessage/status", headers={"Host": host})
        assert conn.getresponse().status == 403

        # Authorized status check -> 200
        conn.request("GET", f"/imessage/status?token={s.token}", headers={"Host": host})
        r = conn.getresponse()
        assert r.status == 200
        body = json.loads(r.read())
        assert body["online"] is True and body["pending_drafts"] == 2

        # Flow SVG served directly from standalone imessage-hub assets
        conn.request("GET", "/imessage/flow.svg", headers={"Host": host})
        r_svg = conn.getresponse()
        assert r_svg.status == 200 and b"<svg" in r_svg.read()

        # Rebuild Voice Twin endpoint
        conn.request("POST", "/imessage/rebuild-voice", "{}", headers={"Host": host, "X-Token": s.token})
        r_rb = conn.getresponse()
        assert r_rb.status == 200 and json.loads(r_rb.read())["ok"] is True
    finally:
        s.jobs.stop()
        s.shutdown()
