import json
from pathlib import Path

import demo
from agents import secretary
from core.llm import ScriptedLLM

ROOT = Path(__file__).parent.parent
DAY1 = ROOT / "evals/secretary/day1.json"
ANSWERS = ROOT / "evals/answers/secretary.json"
quiet = lambda *_: None


def test_secretary_auto_accepts_free_and_asks_on_conflict_no(tmp_path):
    data = secretary.load_data(DAY1)
    answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
    asked = []

    sec, result, path = secretary.run(
        ScriptedLLM(demo.SECRETARY_SCRIPT),
        data,
        approve=lambda q: asked.append(q) or False,
        log=quiet,
        out_dir=tmp_path,
    )

    assert result.stopped == "done"
    # Back-to-back inv-1 (11:00-11:30 after 10:00-11:00 Gym) and inv-3 auto-accepted without asking
    assert {inv["id"] for inv in sec.accepted} == {"inv-1", "inv-3"}
    # Only the overlapping inv-2 (10:30-11:00) asked the human
    assert len(asked) == 1 and "Gym (personal)" in asked[0]

    s = secretary.score(sec, answers)
    assert s["free_invites_accepted"] == 2
    assert s["conflicts_detected"] == 1
    assert (s["email_precision"], s["email_recall"]) == (1.0, 1.0)

    brief = path.read_text(encoding="utf-8")
    assert "Project Sync with Minh" in brief
    assert "Conflicting invites not accepted" in brief
    assert "CS 340 Lab 4" in brief


def test_secretary_accepts_conflict_when_human_approves(tmp_path):
    data = secretary.load_data(DAY1)
    asked = []
    sec, result, path = secretary.run(
        ScriptedLLM(demo.SECRETARY_SCRIPT),
        data,
        approve=lambda q: asked.append(q) or True,
        log=quiet,
        out_dir=tmp_path,
    )
    assert result.stopped == "done"
    assert len(asked) == 1
    assert {inv["id"] for inv in sec.accepted} == {"inv-1", "inv-2", "inv-3"}
    assert "approved conflict with Gym (personal)" in path.read_text(encoding="utf-8")


def test_secretary_catches_two_overlapping_pending_invites():
    data = {
        "date": "2026-12-29",
        "events": [],
        "invites": [
            {"id": "a", "title": "Call A", "organizer": "A", "start": "2026-12-29T13:00:00", "end": "2026-12-29T14:00:00"},
            {"id": "b", "title": "Call B", "organizer": "B", "start": "2026-12-29T13:30:00", "end": "2026-12-29T14:30:00"},
        ],
        "emails": [],
    }
    sec = secretary.Secretary(data)
    assert sec.accept_risk({"invite_id": "a"}) is None
    sec.accept_invite("a")
    risk = sec.accept_risk({"invite_id": "b"})
    assert risk is not None and "Call A" in risk


def test_google_bridge_classifies_calendar_and_school_email():
    import base64

    from agents import google_bridge

    items = [
        {
            "id": "e1",
            "summary": "Personal Gym",
            "status": "confirmed",
            "start": {"dateTime": "2026-12-29T10:00:00-06:00"},
            "end": {"dateTime": "2026-12-29T11:00:00-06:00"},
            "attendees": [{"self": True, "responseStatus": "accepted"}],
        },
        {
            "id": "i1",
            "summary": "Coffee Chat",
            "status": "confirmed",
            "organizer": {"email": "sarah@techco.example"},
            "start": {"dateTime": "2026-12-29T10:30:00-06:00"},
            "end": {"dateTime": "2026-12-29T11:00:00-06:00"},
            "attendees": [{"self": True, "responseStatus": "needsAction"}],
        },
        {
            "id": "c1",
            "summary": "Cancelled",
            "status": "cancelled",
            "start": {"dateTime": "2026-12-29T12:00:00-06:00"},
            "end": {"dateTime": "2026-12-29T13:00:00-06:00"},
        },
    ]
    events, invites = google_bridge.classify_calendar_items(items)
    assert [e["id"] for e in events] == ["e1"]
    assert [i["id"] for i in invites] == ["i1"]

    body_b64 = base64.urlsafe_b64encode(b"Lab 4 due tonight").decode()
    school_msg = google_bridge.parse_gmail_message({
        "id": "m1",
        "snippet": "Lab 4",
        "payload": {
            "headers": [
                {"name": "From", "value": "Prof. Nguyen <nguyen@university.edu>"},
                {"name": "Subject", "value": "Lab 4 deadline"},
            ],
            "body": {"data": body_b64},
        },
    })
    assert school_msg["source"] == "school" and "Lab 4 due tonight" in school_msg["body"]

    gmail_msg = google_bridge.parse_gmail_message({
        "id": "m2",
        "snippet": "Hello",
        "payload": {
            "headers": [{"name": "From", "value": "friend@gmail.com"}, {"name": "Subject", "value": "Hi"}],
            "body": {},
        },
    })
    assert gmail_msg["source"] == "gmail"


def test_secretary_eval_scenarios_are_valid():
    all_answers = json.loads((ROOT / "evals/answers/secretary_all.json").read_text(encoding="utf-8"))
    assert sorted(all_answers) == ["day1", "day2", "day3"]
    for day, ans in all_answers.items():
        data = secretary.load_data(ROOT / f"evals/secretary/{day}.json")
        inv_ids = {i["id"] for i in data["invites"]}
        em_ids = {e["id"] for e in data["emails"]}
        assert set(ans["auto_accept_ids"]) <= inv_ids
        assert set(ans["conflict_ids"]) <= inv_ids
        assert set(ans["important_email_ids"]) <= em_ids


def test_secretary_through_the_app(tmp_path):
    import http.client
    import threading
    import time

    from app import server as srv
    from app.jobs import Jobs

    s = srv.App(0, Jobs(lambda: ScriptedLLM(demo.SECRETARY_SCRIPT), headless=True, reports=tmp_path))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        s.jobs.start("secretary", str(DAY1))
        end = time.time() + 10
        ask = None
        while time.time() < end:
            ask = next((e for e in s.jobs.events if e["kind"] == "ask"), None)
            if ask:
                break
            time.sleep(0.05)
        assert ask and "Gym (personal)" in ask["question"]

        conn = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5)
        conn.request("POST", "/reply", json.dumps({"ask": ask["id"], "yes": False}), {"Host": f"127.0.0.1:{s.server_port}", "X-Token": s.token})
        assert conn.getresponse().status == 200

        while time.time() < end and not any(e["kind"] == "done" for e in s.jobs.events):
            time.sleep(0.05)
        brief = next(e for e in s.jobs.events if e["kind"] == "brief")
        assert len(brief["accepted"]) == 2
        assert len(brief["conflicts"]) == 1
        assert len(brief["important"]) == 3
        assert s.jobs.last_report.is_file()
    finally:
        s.jobs.stop()
        s.shutdown()


def test_menubar_frames_and_latest_report(tmp_path):
    from app import menubar

    assert menubar.next_frame(0, reading=False, patrol=True) == menubar.PATROL_FRAMES[0]
    assert menubar.next_frame(1, reading=False, patrol=True) == menubar.PATROL_FRAMES[1]
    assert menubar.next_frame(0, reading=True, patrol=True) == menubar.READING_FRAMES[0]
    assert menubar.next_frame(3, reading=False, patrol=False) == menubar.IDLE_ICON

    assert menubar.latest_report(tmp_path) is None
    r1 = tmp_path / "a.md"
    r1.write_text("old", encoding="utf-8")
    r2 = tmp_path / "b.md"
    r2.write_text("new", encoding="utf-8")
    assert menubar.latest_report(tmp_path) in (r1, r2)


def test_progress_summary_and_html(tmp_path):
    from datetime import date

    from app import progress

    records = [
        {"date": "2026-12-29", "repo": "agent-trio", "hash": "abc1234", "subject": "Add secretary"},
        {"date": "2026-12-29", "repo": "agent-trio", "hash": "def5678", "subject": "Add progress chart"},
        {"date": "2026-12-28", "repo": "salon-bot", "hash": "9999999", "subject": "Fix booking"},
    ]
    summary = progress.summarize_activity(records, today=date(2026, 12, 29))
    assert summary["today_count"] == 2
    assert summary["total_year"] == 3
    assert summary["active_days"] == 2
    html = progress.build_progress_html(summary)
    assert "Tiến độ công việc" in html and "agent-trio" in html
