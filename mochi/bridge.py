"""Internal bridge between agent-trio and the isolated Mochi modules (Mark LVIII + OpenJarvis)."""
import json
import os
import re
import signal
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MOCHI_DIR = Path(__file__).resolve().parent
MARK_DIR = MOCHI_DIR / "mark-lviii"
OPENJARVIS_DIR = MOCHI_DIR / "openjarvis"
STATE_FILE = MOCHI_DIR / "state.json"
MOCHI_APP = Path("/Applications/Mochi.app")  # built by build_app.sh
DALLAS_TZ = ZoneInfo("America/Chicago")

# App names, or a URL for something with no Mac app.
MORNING_APPS = ("Claude", "Antigravity", "Grok Bot", "https://calendar.google.com", "Gmail")

# Phase 5 deterministic router: prevents Mark LVIII and OpenJarvis from both answering one request.
_OPENJARVIS_PATTERNS = re.compile(
    r"\b(briefing|digest|morning summary|email|gmail|inbox|calendar|schedule|memory|remember|recall|offline|local)\b",
    re.I,
)


def route(request_text: str) -> str:
    """Decide which engine owns a request: 'openjarvis' (brain/memory/briefing) or 'mark_lviii' (voice/PC control)."""
    if _OPENJARVIS_PATTERNS.search(request_text or ""):
        return "openjarvis"
    return "mark_lviii"


def dallas_today(now=None):
    dt = now.astimezone(DALLAS_TZ) if now else datetime.now(DALLAS_TZ)
    return dt.strftime("%Y-%m-%d")


def _load_state(state_file=STATE_FILE):
    p = Path(state_file)
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _save_state(data, state_file=STATE_FILE):
    Path(state_file).write_text(json.dumps(data, indent=2), encoding="utf-8")


def find_mark_pids():
    """Return running PIDs for mochi/mark-lviii/main.py."""
    out = subprocess.run(["pgrep", "-f", "mochi/mark-lviii/main.py"], capture_output=True, text=True)
    if out.returncode != 0:
        return []
    return [int(line) for line in out.stdout.splitlines() if line.strip().isdigit()]


def is_awake():
    return bool(find_mark_pids())


def status():
    """Report installation and live status of Mochi's voice/HUD (Mark LVIII) and local brain (OpenJarvis)."""
    mark_py = MARK_DIR / ".venv/bin/python"
    mark_key = MARK_DIR / "config/api_keys.json"
    oj_bin = OPENJARVIS_DIR / ".venv/bin/jarvis"
    state = _load_state()
    return {
        "name": "Mochi",
        "awake": is_awake(),
        "mark_lviii_cloned": MARK_DIR.is_dir(),
        "mark_lviii_venv": mark_py.is_file(),
        "mark_lviii_configured": mark_key.is_file(),
        "openjarvis_cloned": OPENJARVIS_DIR.is_dir(),
        "openjarvis_ready": oj_bin.is_file(),
        "last_morning_routine": state.get("last_morning_routine", ""),
    }


def run_morning_routine_if_needed(state_file=STATE_FILE, launcher=None, now=None):
    """Run Han's morning apps once per Dallas calendar day on first wake-up."""
    today = dallas_today(now)
    state = _load_state(state_file)
    if state.get("last_morning_routine") == today:
        return False
    opened = []
    for app_name in MORNING_APPS:
        if launcher:
            launcher(app_name)
            opened.append(app_name)
        else:
            target = [app_name] if app_name.startswith("https://") else ["-a", app_name]
            res = subprocess.run(["open", *target], capture_output=True)
            if res.returncode == 0:
                opened.append(app_name)
    state["last_morning_routine"] = today
    state["last_morning_apps"] = opened
    _save_state(state, state_file)
    return True


def launch_mark_lviii():
    """Start Mark LVIII HUD/voice service in its own isolated Python 3.11 venv."""
    py = MARK_DIR / ".venv/bin/python"
    if not py.is_file():
        raise RuntimeError("Mark LVIII venv is not installed yet. Run Phase 1 setup first.")
    if MOCHI_APP.is_dir():  # Launched as an app, so the Dock shows Mochi instead of Python.
        return subprocess.Popen(["open", str(MOCHI_APP)])
    return subprocess.Popen(
        [str(py), str(MARK_DIR / "main.py")],
        cwd=str(MARK_DIR),
        start_new_session=True,
    )


def ask_local_brain(prompt: str, model: str = "qwen2.5:3b", timeout: int = 90) -> str:
    """Query OpenJarvis locally via Ollama (zero cloud API cost)."""
    oj = OPENJARVIS_DIR / ".venv/bin/jarvis"
    if not oj.is_file():
        raise RuntimeError("OpenJarvis is not installed yet. Run Phase 4 setup first.")
    out = subprocess.run(
        [str(oj), "ask", "--engine", "ollama", "--model", model, prompt],
        cwd=str(OPENJARVIS_DIR),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or out.stdout.strip() or "OpenJarvis failed")
    return out.stdout.strip()


def wake(run_morning=True):
    """Wake Mochi HUD; runs morning routine automatically on first wake of the Dallas day."""
    ran_morning = run_morning_routine_if_needed() if run_morning else False
    if not is_awake():
        launch_mark_lviii()
    return {"awake": True, "ran_morning_routine": ran_morning}


def sleep():
    """Put Mochi HUD to sleep / mute by stopping its process cleanly."""
    pids = find_mark_pids()
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    return {"awake": False, "stopped": len(pids)}


def toggle(run_morning=True):
    """Click once to wake Mochi; click again to put Mochi to sleep/mute."""
    return sleep() if is_awake() else wake(run_morning=run_morning)
