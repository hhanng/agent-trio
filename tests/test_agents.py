import json
import subprocess
from pathlib import Path

import pytest

import demo
from agents import browser, debate, repo_watch
from core.llm import ScriptedLLM
from core.loop import Tool, run_agent

SHOP = Path(__file__).parent.parent / "evals/mini/shop"
quiet = lambda *_: None


def echo_tool(**kw):
    return Tool("echo", "", lambda text: text, {"text": {"type": "string"}}, **kw)


def last_outputs(llm):
    return [o for t in llm.requests[-1]["history"] if t["role"] == "tool" for _, o in t["results"]]


def test_loop_returns_tool_result_to_model():
    llm = ScriptedLLM([[("echo", {"text": "hi"})], "ok"])
    result = run_agent(llm, "", "go", [echo_tool()], log=quiet)
    assert (result.text, result.steps, result.stopped) == ("ok", 2, "done")
    assert last_outputs(llm) == [{"result": "hi"}]


def test_errors_and_unknown_tools_do_not_crash():
    llm = ScriptedLLM([[("nope", {}), ("echo", {"wrong": 1})], "ok"])
    run_agent(llm, "", "go", [echo_tool()], log=quiet)
    assert all("error" in o for o in last_outputs(llm))


def test_human_can_say_no():
    ran = []
    tool = Tool("send", "", lambda: ran.append(1), risk=lambda a: "send it")
    llm = ScriptedLLM([[("send", {})], "ok"])
    run_agent(llm, "", "go", [tool], approve=lambda q: False, log=quiet)
    assert not ran and "said no" in last_outputs(llm)[0]["error"]


def test_step_limit_and_repeat_guard():
    many = ScriptedLLM([[("echo", {"text": str(i)})] for i in range(9)])
    assert run_agent(many, "", "go", [echo_tool()], max_steps=4, log=quiet).stopped == "max_steps"
    same = ScriptedLLM([[("echo", {"text": "a"})]] * 9)
    assert run_agent(same, "", "go", [echo_tool()], log=quiet).stopped == "stuck"


def test_gemini_adapter_round_trip(monkeypatch):
    from google.genai import types

    from core.llm import GeminiLLM

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    llm = GeminiLLM()
    call = types.Part(function_call=types.FunctionCall(id="c1", name="echo", args={"text": "hi"}), thought_signature=b"sig")
    answers = [
        types.Content(role="model", parts=[types.Part(text="hmm", thought=True), call]),
        types.Content(role="model", parts=[types.Part(text="done")]),
    ]
    sent = []

    def fake(model, contents, config):
        sent.append((contents, config))
        return types.GenerateContentResponse(candidates=[types.Candidate(content=answers.pop(0))])

    monkeypatch.setattr(llm.client.models, "generate_content", fake)
    result = run_agent(llm, "sys", "go", [echo_tool()], log=quiet)
    contents, config = sent[-1]
    assert result.text == "done"
    assert contents[1].parts[1].thought_signature == b"sig"
    assert contents[2].parts[0].function_response.id == "c1"
    assert contents[2].parts[0].function_response.response == {"result": "hi"}
    assert config.tools[0].function_declarations[0].parameters_json_schema["required"] == ["text"]


def test_repo_agent_saves_real_and_rejects_fake(tmp_path):
    repo, result, path = repo_watch.run(ScriptedLLM(demo.REPO_SCRIPT), SHOP, log=quiet, out_dir=tmp_path)
    assert result.stopped == "done"
    assert [b["path"] for b in repo.bugs] == ["users.py", "cart.py"]
    assert "Made-up" not in path.read_text()


def test_repo_hides_secrets_and_outside_files(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    (tmp_path / "outside.py").write_text("x = 1")
    (root / ".env").write_text("K=1")
    (root / "a.py").write_text('key = "AIza' + "x" * 35 + '"\n')
    (root / "link.py").symlink_to(tmp_path / "outside.py")
    repo = repo_watch.Repo(root)
    assert repo.files() == ["a.py"]
    assert "AIza" not in repo.read_file("a.py", 1) and "AIza" not in str(repo.search("key"))
    for bad in ("../outside.py", ".env", "link.py"):
        with pytest.raises(ValueError):
            repo.read_file(bad, 1)


def test_repo_sees_recent_commits(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    for cmd in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "first"]):
        subprocess.run(["git", "-C", str(tmp_path), *cmd], check=True)
    changes = repo_watch.Repo(tmp_path).recent_changes()
    assert "first" in changes and "a.py" in changes


def test_answers_point_at_real_lines_and_score():
    answers = json.loads((SHOP.parent.parent / "answers/mini.json").read_text())
    s = repo_watch.score([answers[0], {"path": "cart.py", "line": 99}], answers)
    assert (s["found"], s["false_alarms"], s["precision"], s["recall"]) == (1, 1, 0.5, 0.2)
    assert repo_watch.score([], answers)["precision"] == 0.0


def test_debate_roles_and_verdict():
    llm = ScriptedLLM(demo.DEBATE_SCRIPT)
    verdict, turns = debate.run(llm, demo.DEBATE_QUESTION, log=quiet)
    assert len(turns) == 4 and verdict["confidence"] == "medium"
    assert llm.requests[1]["system"] == debate.CRITIC
    assert turns[0][1] in llm.requests[1]["history"][0]["text"]


@pytest.fixture
def site():
    server, url = demo.serve()
    yield url
    server.shutdown()


def test_browser_fills_form_and_blocks_password(site):
    asked = []
    llm = ScriptedLLM(demo.browser_script(site))
    result = browser.run(llm, "join", lambda q: asked.append(q) or True, True, ["127.0.0.1"], log=quiet)
    outputs = last_outputs(llm)
    assert result.stopped == "done"
    assert "must be typed by the human" in outputs[4]["error"]
    assert "Welcome, Test Student! Track: Agents." in outputs[5]["result"]
    assert len(asked) == 1 and "Submit form" in asked[0]


def test_browser_no_means_no_submit(site):
    llm = ScriptedLLM(demo.browser_script(site))
    browser.run(llm, "join", lambda q: False, True, ["127.0.0.1"], log=quiet)
    assert "said no" in last_outputs(llm)[5]["error"]


def test_browser_asks_before_new_site_and_downloads(site, tmp_path):
    with browser.Browser(lambda q: False, True, ["127.0.0.1"], tmp_path / "d") as b:
        assert b.open_risk({"url": "https://evil.example"})
        assert b.open_risk({"url": "https://127.0.0.1.evil.example"})
        with pytest.raises(ValueError):
            b.open_page("file:///etc/passwd")
        b.open_page(site)
        assert "Saved" in b.download(2)
        assert (tmp_path / "d/schedule.csv").read_text().startswith("week")
        with pytest.raises(PermissionError):
            b.page.goto(site.replace("127.0.0.1", "localhost"))
            b.look()
        assert b.page.url == "about:blank"


def test_enter_submits_and_asks_unless_it_is_a_search_box(site):
    with browser.Browser(lambda q: True, True, ["127.0.0.1"]) as b:
        b.open_page(site)
        b.click(1)
        b.type_text(1, "Lan")
        assert b.enter_risk({"number": 1})
        assert "Welcome, Lan!" in b.press_enter(1)
        b.elements[1]["name"] = "q"
        assert b.enter_risk({"number": 1}) is None


def test_ai_failure_midway_keeps_the_bugs_found(tmp_path):
    class Dies(ScriptedLLM):
        def generate(self, *args):
            if not self.script:
                raise RuntimeError("429 quota")
            return super().generate(*args)

    repo, result, path = repo_watch.run(Dies(demo.REPO_SCRIPT[:3]), SHOP, log=quiet, out_dir=tmp_path)
    assert result.stopped == "error" and len(repo.bugs) == 2
    assert "incomplete" in path.read_text(encoding="utf-8")


def test_repo_reads_vietnamese_file_names(tmp_path):
    (tmp_path / "bài tập.py").write_text("x = 1\n")
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    assert repo_watch.Repo(tmp_path).files() == ["bài tập.py"]


def test_browser_takes_one_action_per_turn(site):
    llm = ScriptedLLM([[("open_page", {"url": site})], [("click", {"number": 1}), ("click", {"number": 4})], "ok"])
    browser.run(llm, "join", lambda q: True, True, ["127.0.0.1"], log=quiet)
    assert "one action at a time" in last_outputs(llm)[2]["error"]


def test_browser_returns_after_refused_popup(site):
    with browser.Browser(lambda q: False, True, ["127.0.0.1"]) as b:
        b.open_page(site)
        other = site.replace("127.0.0.1", "localhost")
        b.page.evaluate("u => { const a = document.querySelector('a'); a.href = u; a.target = '_blank'; }", other)
        assert "Back on the previous page" in b.click(1)
        assert b.page.url == site


@pytest.mark.parametrize("label", ["Security code", "Số thẻ", "Mã OTP", "CVV", "Mật khẩu", "Card number"])
def test_browser_secret_labels(label):
    assert browser.SECRET_FIELD.search(label)


def test_browser_plain_text_box_needs_no_approval():
    b = browser.Browser()
    b.page = type("P", (), {"url": "http://a.com/"})
    b.elements = {1: dict(tag="input", type="", label="Name", href="", name="n", autocomplete="")}
    assert b.click_risk({"number": 1}) is None


def test_repo_history_stays_inside_the_folder(tmp_path):
    shop = tmp_path / "shop"
    shop.mkdir()
    (tmp_path / "answers.py").write_text("x = 1\n")
    (shop / "cart.py").write_text("y = 1\n")
    git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t"]
    for cmd in (["init", "-q"], ["add", "answers.py"], ["commit", "-qm", "leak"], ["add", "."], ["commit", "-qm", "shop code"]):
        subprocess.run([*git, *cmd], check=True)
    changes = repo_watch.Repo(shop).recent_changes()
    assert "cart.py" in changes and "shop/cart.py" not in changes
    assert "leak" not in changes and "answers.py" not in changes


def test_new_gemini_key_format_is_hidden(tmp_path):
    (tmp_path / "a.py").write_text('key = "AQ.' + "x" * 50 + '"\n')
    assert "xxxx" not in repo_watch.Repo(tmp_path).read_file("a.py", 1)
