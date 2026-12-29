import http.client
import json
import threading
import time

import pytest

import demo
from app import server as srv
from app.jobs import Jobs, explain
from core.llm import ScriptedLLM


@pytest.fixture
def start(tmp_path):
    servers = []

    def make(script, **kw):
        s = srv.App(0, Jobs(lambda: ScriptedLLM(script), headless=True, reports=tmp_path, **kw))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        servers.append(s)
        return s

    yield make
    for s in servers:
        s.jobs.stop()
        s.shutdown()


def call(s, method, path, body=None, token=None, host=None):
    c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5)
    headers = {"Host": host or f"127.0.0.1:{s.server_port}"}
    if token:
        headers["X-Token"] = token
    c.request(method, path, json.dumps(body or {}), headers)
    r = c.getresponse()
    return r.status, r.read()


def wait(jobs, *kinds, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        for e in jobs.events:
            if e["kind"] in kinds:
                return e
        time.sleep(0.05)
    raise AssertionError([e["kind"] for e in jobs.events])


def test_debate_through_the_app(start):
    s = start(demo.DEBATE_SCRIPT)
    assert call(s, "POST", "/run", {"agent": "debate", "text": "x"}, s.token)[0] == 200
    wait(s.jobs, "done")
    kinds = [e["kind"] for e in s.jobs.events]
    assert kinds == ["start", "turn", "turn", "turn", "turn", "verdict", "done"]


def test_repo_through_the_app(start):
    from pathlib import Path

    s = start(demo.REPO_SCRIPT)
    s.jobs.start("repo", str(Path(srv.HERE.parent / "evals/mini/shop")))
    wait(s.jobs, "done")
    bugs = next(e for e in s.jobs.events if e["kind"] == "bugs")["bugs"]
    assert [b["severity"] for b in bugs] == ["high", "medium"] and s.jobs.last_report.is_file()


@pytest.mark.parametrize("yes", [True, False])
def test_browser_waits_for_the_button(start, yes):
    site, url = demo.serve()
    s = start(demo.browser_script(url))
    s.jobs.start("browser", "join")
    first = wait(s.jobs, "ask")
    assert "open http://127.0.0.1" in first["question"]
    call(s, "POST", "/reply", {"ask": first["id"] + 5, "yes": True}, s.token)
    time.sleep(0.2)
    assert not any(e["kind"] == "answered" for e in s.jobs.events)
    call(s, "POST", "/reply", {"ask": first["id"], "yes": yes}, s.token)
    assert wait(s.jobs, "answered")["yes"] is yes
    s.jobs.stop()
    wait(s.jobs, "stopped", "done")
    site.shutdown()


def test_stop_while_a_question_is_open(start):
    s = start([[("open_page", {"url": "https://example.com"})]])
    s.jobs.start("browser", "go")
    wait(s.jobs, "ask")
    with pytest.raises(ValueError):
        s.jobs.start("debate", "x")
    call(s, "POST", "/stop", token=s.token)
    wait(s.jobs, "stopped")
    s.jobs.thread.join(5)
    assert not s.jobs.running()


def test_other_pages_cannot_use_the_app(start):
    s = start([])
    assert call(s, "POST", "/run", {"agent": "debate", "text": "x"})[0] == 403
    assert call(s, "POST", "/run", {"agent": "debate", "text": "x"}, "guess")[0] == 403
    assert call(s, "GET", "/", host="evil.example")[0] == 403
    assert call(s, "GET", "/events?token=bad")[0] == 403
    assert call(s, "GET", "/fonts/..%2f..%2f.env")[0] == 404
    assert not s.jobs.events


def test_errors_are_explained():
    assert "Hết lượt" in explain("429 RESOURCE_EXHAUSTED")
    assert "key" in explain("400 API key not valid")
