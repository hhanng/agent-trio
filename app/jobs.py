import re
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEP = re.compile(r"^\s*\[(\d+)\] (\w+) (.*)$", re.S)
TURN = re.compile(r"^\s*--- (PROPOSER|CRITIC) \(round (\d+)\) ---\n(.*)$", re.S)
HOST = re.compile(r"(?:https?://)?((?:[\w-]+\.)+[a-z]{2,})(?=[/\s:,.?!]|$)", re.I)


class Stopped(Exception):
    pass


def make_llm():
    from dotenv import load_dotenv

    from core.llm import GeminiLLM

    load_dotenv(ROOT / ".env", override=True)
    return GeminiLLM()


def explain(error):
    text = str(error)
    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        return "Hết lượt Gemini lúc này. Đợi một lát rồi chạy lại."
    if "API key" in text or "API_KEY" in text or "401" in text or "403" in text:
        return "Gemini không nhận key. Kiểm tra lại key trong file .env."
    if "503" in text or "UNAVAILABLE" in text or "overloaded" in text:
        return "Gemini đang quá tải. Thử lại sau vài phút."
    if "Executable doesn't exist" in text:
        return "Chưa có trình duyệt cho agent. Chạy lại setup.sh trong Terminal."
    return f"Agent bị lỗi: {text[:300]}"


class Jobs:
    """Runs one agent at a time and records what happens as a list of events."""

    def __init__(self, llm_factory=make_llm, headless=False, reports=ROOT / "reports"):
        self.llm_factory = llm_factory
        self.headless = headless
        self.reports = reports
        self.changed = threading.Condition()
        self.events = []
        self.count = 0
        self.thread = None
        self.stop_flag = False
        self.question = None
        self.answer = None
        self.last_report = None

    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def emit(self, kind, **data):
        with self.changed:
            self.count += 1
            self.events.append({"id": self.count, "kind": kind, **data})
            self.changed.notify_all()

    def after(self, last_id, timeout):
        with self.changed:
            self.changed.wait_for(lambda: self.count > last_id, timeout)
            return [e for e in self.events if e["id"] > last_id]

    def start(self, agent, text):
        text = text.strip()
        if agent not in ("browser", "repo", "debate", "secretary", "imessage") or not text:
            raise ValueError("Chưa có nội dung để chạy.")
        with self.changed:
            if self.running():
                raise ValueError("Đang có agent chạy. Bấm Dừng trước.")
            self.events = []
            self.stop_flag = False
            self.question = None
            self.thread = threading.Thread(target=self.work, args=(agent, text), daemon=True)
        self.emit("start", agent=agent, text=text)
        self.thread.start()

    def stop(self):
        with self.changed:
            self.stop_flag = True
            self.changed.notify_all()

    def check(self):
        if self.stop_flag:
            raise Stopped

    def approve(self, question):
        with self.changed:
            self.question = self.count + 1
            self.answer = None
            number = self.question
        self.emit("ask", question=question)
        with self.changed:
            self.changed.wait_for(lambda: self.answer is not None or self.stop_flag)
            yes = bool(self.answer) and not self.stop_flag
            self.question = None
        self.emit("answered", ask=number, yes=yes)
        self.check()
        return yes

    def reply(self, number, yes):
        with self.changed:
            if self.question == number and self.answer is None:
                self.answer = bool(yes)
                self.changed.notify_all()

    def log(self, line=""):
        self.check()
        line = str(line)
        if m := TURN.match(line):
            self.emit("turn", who=m[1].lower(), round=int(m[2]), text=m[3])
        elif m := STEP.match(line):
            self.emit("step", number=int(m[1]), tool=m[2], args=m[3])
        elif line.strip().startswith("!"):
            self.emit("problem", text=line.strip()[2:])

    def work(self, agent, text):
        began = time.time()
        try:
            getattr(self, f"run_{agent}")(self.llm_factory(), text)
            self.emit("done", seconds=round(time.time() - began))
        except Stopped:
            self.emit("stopped")
        except (Exception, SystemExit) as e:
            self.emit("stopped") if self.stop_flag else self.emit("error", text=explain(e))

    def finish(self, result):
        self.check()
        if result.stopped == "error":
            self.emit("problem", text=explain(result.text))
        self.emit("result", text=result.text, complete=result.stopped == "done")

    def run_browser(self, llm, text):
        from agents import browser

        self.finish(browser.run(llm, text, self.approve, self.headless, HOST.findall(text), log=self.log))

    def run_repo(self, llm, text):
        from agents import repo_watch

        repo, result, path = repo_watch.run(llm, text, "7 days ago", log=self.log, out_dir=self.reports, language="Vietnamese")
        self.last_report = path
        order = repo_watch.SEVERITIES
        self.emit("bugs", name=repo.root.name, bugs=sorted(repo.bugs, key=lambda b: order.index(b["severity"])))
        self.finish(result)

    def run_imessage(self, llm, text):
        from agents import imessage_bridge

        _, result = imessage_bridge.run(llm, text, log=self.log)
        self.finish(result)

    def run_debate(self, llm, text):
        from agents import debate

        verdict, _ = debate.run(llm, text, log=self.log)
        self.check()
        self.emit("verdict", **verdict)

    def run_secretary(self, llm, text):
        from agents import google_bridge, secretary

        on_accept = None
        if text.strip().lower() == "google":
            data, on_accept = google_bridge.load_google_day(
                credentials_path=ROOT / "credentials.json",
                token_path=ROOT / "token.json",
            )
        else:
            p = Path(text).expanduser()
            data = secretary.load_data(p if p.is_file() else ROOT / "evals/secretary/day1.json")
        sec, result, path = secretary.run(
            llm,
            data,
            approve=self.approve,
            log=self.log,
            out_dir=self.reports,
            language="Vietnamese",
            on_accept=on_accept,
        )
        self.last_report = path
        self.emit(
            "brief",
            date=sec.date,
            accepted=sec.accepted,
            conflicts=[
                {"title": inv["title"], "organizer": inv["organizer"], "conflicts": sec.conflicts_seen[inv["id"]]}
                for inv in sec.invites.values()
                if inv.get("status", "pending") == "pending" and inv["id"] in sec.conflicts_seen
            ],
            important=sec.important,
        )
        self.finish(result)

    def run_imessage(self, llm, text):
        from agents import imessage_bridge

        _, result = imessage_bridge.run(llm, text, log=self.log)
        self.finish(result)
