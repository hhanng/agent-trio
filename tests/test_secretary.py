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
