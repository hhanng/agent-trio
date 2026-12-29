"""macOS Menu Bar companion for Agent Trio: animated icon that patrols and periodically checks your day."""
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PATROL_FRAMES = ["🤖···", "·🤖··", "··🤖·", "···🤖", "··🤖·", "·🤖··"]
READING_FRAMES = ["👀 đọc.", "👀 đọc..", "👀 đọc..."]
IDLE_ICON = "🤖"


def next_frame(index, reading=False, patrol=True):
    """Return the next menu-bar title string for the current state."""
    if reading:
        return READING_FRAMES[index % len(READING_FRAMES)]
    if patrol:
        return PATROL_FRAMES[index % len(PATROL_FRAMES)]
    return IDLE_ICON


def latest_report(reports_dir=ROOT / "reports"):
    folder = Path(reports_dir)
    if not folder.is_dir():
        return None
    files = sorted(folder.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def run_menubar():
    import rumps
    from agents import google_bridge

    class AgentTrioBar(rumps.App):
        def __init__(self):
            super().__init__(PATROL_FRAMES[0], quit_button="Thoát")
            self.frame = 0
            self.patrol = True
            self.auto_check = True
            self.reading = False
            self.last_check = time.time()
            self.check_interval = 3600  # 1 hour

            self.patrol_item = rumps.MenuItem("Chạy vòng vòng", callback=self.toggle_patrol)
            self.patrol_item.state = True
            self.auto_item = rumps.MenuItem("Tự xuất hiện đọc mỗi giờ", callback=self.toggle_auto)
            self.auto_item.state = True
            self.status_item = rumps.MenuItem("Trạng thái: Đang canh máy")
            self.status_item.set_callback(None)

            self.menu = [
                self.status_item,
                None,
                rumps.MenuItem("Mở cửa sổ Agent Trio", callback=self.open_app),
                rumps.MenuItem("Thư ký: Đọc lịch & Gmail ngay", callback=self.check_now),
                rumps.MenuItem("Mở báo cáo gần nhất", callback=self.open_latest),
                None,
                self.patrol_item,
                self.auto_item,
            ]

        @rumps.timer(0.6)
        def animate(self, _):
            self.frame += 1
            self.title = next_frame(self.frame, reading=self.reading, patrol=self.patrol)
            if self.auto_check and not self.reading and (time.time() - self.last_check) >= self.check_interval:
                self.start_check(background=True)

        def toggle_patrol(self, sender):
            self.patrol = not self.patrol
            sender.state = self.patrol
            self.title = next_frame(self.frame, reading=self.reading, patrol=self.patrol)

        def toggle_auto(self, sender):
            self.auto_check = not self.auto_check
            sender.state = self.auto_check

        def open_app(self, _):
            subprocess.Popen([str(ROOT / ".venv/bin/python"), str(ROOT / "app/server.py"), "--detach"])

        def open_latest(self, _):
            report = latest_report()
            if report:
                subprocess.Popen(["open", "-e", str(report)])
            else:
                google_bridge.notify_mac("Agent Trio", "Chưa có báo cáo nào trong reports/.")

        def check_now(self, _):
            self.start_check(background=False)

        def start_check(self, background=False):
            if self.reading:
                return
            self.reading = True
            self.last_check = time.time()
            self.status_item.title = "Trạng thái: Đang đọc lịch & email..."
            threading.Thread(target=self._do_check, args=(background,), daemon=True).start()

        def _do_check(self, background):
            try:
                cred = ROOT / "credentials.json"
                if cred.exists():
                    cmd = [str(ROOT / ".venv/bin/python"), str(ROOT / "main.py"), "secretary", "--google", "--notify"]
                    out = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=180)
                    if out.returncode == 0:
                        self.status_item.title = f"Đã đọc lúc {time.strftime('%H:%M')}"
                    else:
                        self.status_item.title = "Lỗi khi đọc (xem log)"
                        if not background:
                            google_bridge.notify_mac("Agent Trio", "Có lỗi khi đọc Google. Mở cửa sổ app để xem.")
                else:
                    cmd = [str(ROOT / ".venv/bin/python"), str(ROOT / "main.py"), "secretary", "--demo", "--notify"]
                    subprocess.run(cmd, cwd=str(ROOT), input="n\n", capture_output=True, text=True, timeout=60)
                    self.status_item.title = f"Demo lúc {time.strftime('%H:%M')} (chưa có credentials.json)"
            finally:
                self.reading = False

    AgentTrioBar().run()


if __name__ == "__main__":
    run_menubar()
