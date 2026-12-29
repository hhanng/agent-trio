"""macOS Menu Bar + Floating Corner Buddy for Agent Trio."""
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PATROL_FRAMES = ["🤖", "🤖·", "🤖··", "🤖·"]
READING_FRAMES = ["👀 đọc.", "👀 đọc..", "👀 đọc..."]
IDLE_ICON = "🤖"


def next_frame(index, reading=False, patrol=True):
    """Return the next status label for the current state."""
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


def make_corner_buddy(on_click):
    """Create a small always-on-top rounded pill in the bottom-right corner of the Mac screen."""
    import AppKit
    import Foundation

    width, height = 138, 38
    screen = AppKit.NSScreen.mainScreen().visibleFrame()
    base_x = screen.origin.x + screen.size.width - width - 18
    base_y = screen.origin.y + 18

    rect = Foundation.NSMakeRect(base_x, base_y, width, height)
    win = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        rect,
        AppKit.NSWindowStyleMaskBorderless,
        AppKit.NSBackingStoreBuffered,
        False,
    )
    win.setLevel_(AppKit.NSFloatingWindowLevel)
    win.setOpaque_(False)
    win.setBackgroundColor_(AppKit.NSColor.clearColor())
    win.setHasShadow_(True)
    win.setCollectionBehavior_(
        AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
        | AppKit.NSWindowCollectionBehaviorStationary
    )

    class BuddyButton(AppKit.NSButton):
        def mouseDown_(self, event):
            on_click(None)

    btn = BuddyButton.alloc().initWithFrame_(Foundation.NSMakeRect(0, 0, width, height))
    btn.setBordered_(False)
    btn.setWantsLayer_(True)
    layer = btn.layer()
    layer.setCornerRadius_(19.0)
    layer.setBackgroundColor_(AppKit.NSColor.colorWithCalibratedRed_green_blue_alpha_(0.17, 0.05, 0.11, 0.92).CGColor())
    layer.setBorderWidth_(2.0)
    layer.setBorderColor_(AppKit.NSColor.colorWithCalibratedRed_green_blue_alpha_(1.0, 0.69, 0.78, 0.95).CGColor())

    attrs = {
        AppKit.NSForegroundColorAttributeName: AppKit.NSColor.colorWithCalibratedRed_green_blue_alpha_(0.98, 0.93, 0.93, 1.0),
        AppKit.NSFontAttributeName: AppKit.NSFont.boldSystemFontOfSize_(13.0),
    }

    def set_text(text):
        btn.setAttributedTitle_(Foundation.NSAttributedString.alloc().initWithString_attributes_(text, attrs))

    set_text("🤖 Agent Trio")
    win.setContentView_(btn)
    win.orderFrontRegardless()

    state = {"offset": 0, "dir": -1, "base_x": base_x, "base_y": base_y, "visible": True}

    def step(text, patrol=True):
        set_text(text)
        if not state["visible"]:
            return
        if patrol:
            state["offset"] += state["dir"] * 12
            if state["offset"] <= -120:
                state["dir"] = 1
            elif state["offset"] >= 0:
                state["dir"] = -1
            win.setFrameOrigin_(Foundation.NSMakePoint(state["base_x"] + state["offset"], state["base_y"]))

    def set_visible(show):
        state["visible"] = show
        if show:
            win.orderFrontRegardless()
        else:
            win.orderOut_(None)

    return step, set_visible


def run_menubar():
    import rumps
    from agents import google_bridge

    class AgentTrioBar(rumps.App):
        def __init__(self):
            super().__init__(IDLE_ICON, quit_button="Thoát")
            self.frame = 0
            self.patrol = True
            self.auto_check = True
            self.reading = False
            self.show_buddy = True
            self.last_check = time.time()
            self.check_interval = 3600  # 1 hour

            self.buddy_step, self.buddy_visible = make_corner_buddy(self.open_app)

            self.buddy_item = rumps.MenuItem("Hiện robot ở góc màn hình", callback=self.toggle_buddy)
            self.buddy_item.state = True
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
                self.buddy_item,
                self.patrol_item,
                self.auto_item,
            ]

        @rumps.timer(0.5)
        def animate(self, _):
            self.frame += 1
            self.title = "👀" if self.reading else IDLE_ICON
            label = next_frame(self.frame, reading=self.reading, patrol=self.patrol)
            buddy_text = f"{label}" if self.reading else f"{label} Agent Trio"
            self.buddy_step(buddy_text, patrol=self.patrol and not self.reading)
            if self.auto_check and not self.reading and (time.time() - self.last_check) >= self.check_interval:
                self.start_check(background=True)

        def toggle_buddy(self, sender):
            self.show_buddy = not self.show_buddy
            sender.state = self.show_buddy
            self.buddy_visible(self.show_buddy)

        def toggle_patrol(self, sender):
            self.patrol = not self.patrol
            sender.state = self.patrol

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
