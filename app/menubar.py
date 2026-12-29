"""macOS Menu Bar + Peek-In Companion for Agent Trio.

Stays hidden by default so your screen stays clean. Peeks out briefly from the
right edge when there is a morning brief, important email, or new git commit,
then slides back out of sight. Supports custom robot avatar images (app/avatar.png).
"""
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

AVATAR_PATH = ROOT / "app/avatar.png"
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


def pick_avatar_image():
    """Open native macOS file picker so the user can choose their own robot image."""
    script = 'POSIX path of (choose file of type {"public.png", "public.jpeg", "org.webmproject.webp"} with prompt "Chọn hình con robot của bạn")'
    out = subprocess.run(["osascript", "-e", "activate", "-e", script], capture_output=True, text=True)
    chosen = out.stdout.strip()
    if out.returncode == 0 and chosen and Path(chosen).is_file():
        shutil.copy2(chosen, AVATAR_PATH)
        return AVATAR_PATH
    return None


def snapshot_git_heads(base_dir=None):
    from app import progress

    heads = {}
    for repo in progress.find_git_repos(base_dir):
        out = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5)
        if out.returncode == 0:
            heads[repo.name] = out.stdout.strip()
    return heads


def make_peek_buddy(on_click):
    """Create a hidden-by-default floating companion that slides out from the right edge when needed."""
    import AppKit
    import Foundation

    width, height = 270, 56
    screen = AppKit.NSScreen.mainScreen().visibleFrame()
    hidden_x = screen.origin.x + screen.size.width + 20
    shown_x = screen.origin.x + screen.size.width - width - 16
    base_y = screen.origin.y + 22

    rect = Foundation.NSMakeRect(hidden_x, base_y, width, height)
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

    class ClickView(AppKit.NSView):
        def mouseDown_(self, event):
            on_click(None)

    root_view = ClickView.alloc().initWithFrame_(Foundation.NSMakeRect(0, 0, width, height))
    root_view.setWantsLayer_(True)
    layer = root_view.layer()
    layer.setCornerRadius_(28.0)
    # Soft blush-cream palette matching vuhanhan.com
    layer.setBackgroundColor_(AppKit.NSColor.colorWithCalibratedRed_green_blue_alpha_(1.0, 0.976, 0.98, 0.96).CGColor())
    layer.setBorderWidth_(2.0)
    layer.setBorderColor_(AppKit.NSColor.colorWithCalibratedRed_green_blue_alpha_(0.88, 0.55, 0.63, 0.95).CGColor())

    img_view = AppKit.NSImageView.alloc().initWithFrame_(Foundation.NSMakeRect(8, 8, 40, 40))
    img_view.setImageScaling_(AppKit.NSImageScaleProportionallyUpOrDown)
    img_view.setWantsLayer_(True)
    img_view.layer().setCornerRadius_(20.0)
    img_view.layer().setMasksToBounds_(True)
    root_view.addSubview_(img_view)

    label = AppKit.NSTextField.labelWithString_("Mochi")
    label.setFrame_(Foundation.NSMakeRect(56, 10, width - 68, 36))
    label.setTextColor_(AppKit.NSColor.colorWithCalibratedRed_green_blue_alpha_(0.12, 0.16, 0.11, 1.0))
    label.setFont_(AppKit.NSFont.systemFontOfSize_weight_(12.5, AppKit.NSFontWeightSemibold))
    label.setLineBreakMode_(AppKit.NSLineBreakByTruncatingTail)
    label.setMaximumNumberOfLines_(2)
    root_view.addSubview_(label)

    def reload_avatar():
        if AVATAR_PATH.is_file():
            img = AppKit.NSImage.alloc().initWithContentsOfFile_(str(AVATAR_PATH))
            if img:
                img_view.setImage_(img)
                return True
        img_view.setImage_(None)
        return False

    reload_avatar()
    win.setContentView_(root_view)
    win.orderOut_(None)

    state = {"mode": "hidden", "x": hidden_x, "hide_at": 0.0}

    def peek(message, seconds=7.0):
        has_img = reload_avatar()
        label.setStringValue_(message if has_img else f"🤖 {message}")
        state["mode"] = "in"
        state["hide_at"] = time.time() + seconds
        win.orderFrontRegardless()

    def tick():
        mode = state["mode"]
        if mode == "hidden":
            return
        if mode == "in":
            state["x"] += (shown_x - state["x"]) * 0.35
            if abs(state["x"] - shown_x) < 1.5:
                state["x"] = shown_x
                state["mode"] = "shown"
            win.setFrameOrigin_(Foundation.NSMakePoint(state["x"], base_y))
        elif mode == "shown":
            if time.time() >= state["hide_at"]:
                state["mode"] = "out"
        elif mode == "out":
            state["x"] += (hidden_x - state["x"]) * 0.3
            win.setFrameOrigin_(Foundation.NSMakePoint(state["x"], base_y))
            if abs(state["x"] - hidden_x) < 2.0:
                state["x"] = hidden_x
                state["mode"] = "hidden"
                win.orderOut_(None)

    return peek, tick, reload_avatar


def run_menubar():
    import rumps
    from agents import google_bridge
    from app import progress

    class AgentTrioBar(rumps.App):
        def __init__(self):
            super().__init__(IDLE_ICON, quit_button="Thoát")
            self.auto_check = True
            self.reading = False
            self.last_email_check = time.time()
            self.last_git_check = time.time()
            self.email_interval = 1800  # 30 minutes
            self.git_interval = 300     # 5 minutes
            self.git_heads = snapshot_git_heads()

            self.peek, self.tick_buddy, self.reload_avatar = make_peek_buddy(self.open_app)

            self.auto_item = rumps.MenuItem("Tự kiểm tra email & commit", callback=self.toggle_auto)
            self.auto_item.state = True
            self.status_item = rumps.MenuItem("Trạng thái: Đang ẩn chờ việc")
            self.status_item.set_callback(None)

            self.menu = [
                self.status_item,
                None,
                rumps.MenuItem("Đánh thức / Tắt Mochi (Voice HUD)", callback=self.toggle_mochi),
                rumps.MenuItem("Mở cửa sổ Mochi", callback=self.open_app),
                rumps.MenuItem("Thư ký: Đọc lịch & Gmail ngay", callback=self.check_now),
                rumps.MenuItem("Xem biểu đồ tiến độ (Ngày/Tháng/Năm)", callback=self.open_progress),
                rumps.MenuItem("Mở báo cáo gần nhất", callback=self.open_latest),
                None,
                rumps.MenuItem("Đổi hình robot (chọn ảnh)...", callback=self.change_avatar),
                rumps.MenuItem("Gọi robot thò ra xem thử", callback=self.test_peek),
                self.auto_item,
            ]

        @rumps.timer(0.05)
        def animate_tick(self, _):
            self.tick_buddy()
            now = time.time()
            if not self.auto_check or self.reading:
                return
            if now - self.last_git_check >= self.git_interval:
                self.last_git_check = now
                threading.Thread(target=self._watch_git, daemon=True).start()
            if now - self.last_email_check >= self.email_interval:
                self.start_check(background=True)

        def _watch_git(self):
            new_heads = snapshot_git_heads()
            changed = [name for name, h in new_heads.items() if self.git_heads.get(name) != h]
            self.git_heads = new_heads
            if changed:
                progress.generate_progress_report()
                names = ", ".join(changed[:2])
                self.status_item.title = f"Commit mới ở {names} ({time.strftime('%H:%M')})"
                self.peek(f"Có commit mới ở {names} — bấm xem tiến độ!", seconds=7.0)

        def toggle_auto(self, sender):
            self.auto_check = not self.auto_check
            sender.state = self.auto_check

        def test_peek(self, _):
            self.peek("Mình đây! Mình sẽ ẩn và chỉ thò ra khi có việc.", seconds=6.0)

        def change_avatar(self, _):
            chosen = pick_avatar_image()
            if chosen:
                self.reload_avatar()
                self.peek("Đã đổi hình robot mới rồi nè!", seconds=6.0)

        def open_app(self, _):
            subprocess.Popen([str(ROOT / ".venv/bin/python"), str(ROOT / "app/server.py"), "--detach"])

        def toggle_mochi(self, _):
            from mochi import bridge

            res = bridge.toggle(run_morning=True)
            if res["awake"]:
                msg = "Chào buổi sáng Han! Mochi đã mở Claude, Antigravity, Grok Bot, Calendar & Gmail." if res.get("ran_morning_routine") else "Mochi đã thức dậy!"
                self.status_item.title = "Mochi: Đang thức (Voice HUD)"
                self.peek(msg, seconds=6.0)
            else:
                self.status_item.title = "Mochi: Đã tắt tiếng / ngủ"
                self.peek("Mochi đi ngủ đây.", seconds=4.0)

        def open_progress(self, _):
            summary, path = progress.generate_progress_report()
            subprocess.Popen(["open", str(path)])
            self.peek(f"Hôm nay bạn đã có {summary['today_count']} commit!", seconds=6.0)

        def open_latest(self, _):
            report = latest_report()
            if report:
                subprocess.Popen(["open", "-e", str(report)])
            else:
                google_bridge.notify_mac("Mochi", "Chưa có báo cáo nào trong reports/.")

        def check_now(self, _):
            self.start_check(background=False)

        def start_check(self, background=False):
            if self.reading:
                return
            self.reading = True
            self.last_email_check = time.time()
            self.title = "👀"
            self.status_item.title = "Trạng thái: Đang đọc lịch & email..."
            if not background:
                self.peek("Đang kiểm tra lịch & Gmail cho bạn...", seconds=5.0)
            threading.Thread(target=self._do_check, args=(background,), daemon=True).start()

        def _do_check(self, background):
            try:
                cred = ROOT / "credentials.json"
                if cred.exists():
                    cmd = [str(ROOT / ".venv/bin/python"), str(ROOT / "main.py"), "secretary", "--google", "--notify"]
                    out = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=180)
                    if out.returncode == 0:
                        self.status_item.title = f"Đã đọc lúc {time.strftime('%H:%M')}"
                        self.peek("Vừa đọc xong lịch & Gmail — bấm để xem!", seconds=7.0)
                    else:
                        self.status_item.title = "Lỗi khi đọc (xem log)"
                else:
                    cmd = [str(ROOT / ".venv/bin/python"), str(ROOT / "main.py"), "secretary", "--demo", "--notify"]
                    subprocess.run(cmd, cwd=str(ROOT), input="n\n", capture_output=True, text=True, timeout=60)
                    self.status_item.title = f"Demo lúc {time.strftime('%H:%M')} (chưa có credentials.json)"
                    if not background:
                        self.peek("Đã chạy thử xong! Thêm credentials.json để nối Gmail thật.", seconds=7.0)
            finally:
                self.reading = False
                self.title = IDLE_ICON

    AgentTrioBar().run()


if __name__ == "__main__":
    run_menubar()
