import functools
import http.server
import threading
from pathlib import Path

SITE = Path(__file__).parent / "site"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(SITE))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/index.html"


def browser_script(url):
    return [
        [("open_page", {"url": url})],
        [("click", {"number": 1})],
        [("type_text", {"number": 1, "text": "Test Student"})],
        [("type_text", {"number": 2, "text": "Agents"})],
        [("type_text", {"number": 3, "text": "hunter2"})],
        [("click", {"number": 4})],
        "Demo finished. The password step was blocked on purpose.",
    ]


def bug(path, line, quote, severity, title, why, fix):
    return ("report_bug", dict(path=path, line=line, quote=quote, severity=severity, title=title, why=why, fix=fix))


REPO_SCRIPT = [
    [("recent_changes", {}), ("list_files", {})],
    [("read_file", {"path": "cart.py", "start_line": 1}), ("read_file", {"path": "users.py", "start_line": 1})],
    [
        bug("users.py", 5, "query = f\"SELECT id, email FROM users WHERE email = '{email}'\"", "high", "SQL injection",
            "An email like ' OR '1'='1 returns a user that should not match.",
            'db.execute("SELECT id, email FROM users WHERE email = ?", (email,))'),
        bug("cart.py", 1, "def add_item(item, cart=[]):", "medium", "All carts share one list",
            "Calling add_item twice without a cart mixes both customers' items.", "Use cart=None and create a new list inside."),
        bug("cart.py", 11, "return amount * percent", "medium", "Made-up line",
            "This report is wrong on purpose, to show that it gets rejected.", "None"),
    ],
    "Demo finished: 2 bugs saved, and 1 made-up report was rejected.",
]

DEBATE_QUESTION = "I have 6 free hours a week. Should I build one agent deeply or three small ones?"
DEBATE_SCRIPT = [
    "Build one deeply. Six hours is too little to finish three, and a finished project with real users is easier to explain.",
    "The risk is picking the wrong one and losing a month. You ignored a third option: test three ideas for one hour each.",
    "Good point. New plan: spend week one testing three ideas for two hours each, then go deep on the best one.",
    "That fixes the main risk. The weak spot now is having no rule for picking the winner.",
    [("decide", dict(
        decision="Test three small versions in week one, then go deep on one.",
        reason="It keeps the depth and removes the risk of a blind choice.",
        biggest_risk="Week one turns into a month of testing.",
        first_step="Write down the three ideas and the rule for picking one.",
        confidence="medium",
        change_my_mind="A deadline in the next two weeks. Then pick one today.",
    ))],
    "Done.",
]

SECRETARY_SCRIPT = [
    [("list_calendar_events", {}), ("list_pending_invites", {}), ("list_emails", {"source": "all"})],
    [("check_conflict", {"invite_id": "inv-1"}), ("check_conflict", {"invite_id": "inv-2"}), ("check_conflict", {"invite_id": "inv-3"})],
    [("accept_invite", {"invite_id": "inv-1"}), ("accept_invite", {"invite_id": "inv-2"}), ("accept_invite", {"invite_id": "inv-3"})],
    [("read_email", {"email_id": "em-1"}), ("read_email", {"email_id": "em-2"}), ("read_email", {"email_id": "em-4"})],
    [
        ("flag_important", {"email_id": "em-1", "category": "school", "summary": "CS 340 Lab 4 due tonight 11:59 PM on Canvas.", "action": "Submit GitHub repo link before 11:59 PM."}),
        ("flag_important", {"email_id": "em-2", "category": "work", "summary": "Recruiter Sarah Lee asked for your latest resume before the chat.", "action": "Reply with updated resume PDF."}),
        ("flag_important", {"email_id": "em-4", "category": "school", "summary": "Spring registration advising hold requires a 2-minute form.", "action": "Submit portal form before Jan 2."}),
    ],
    "Demo finished: auto-accepted 2 free invites, asked approval for 1 conflicting invite, and flagged 3 important Gmail/School emails.",
]
