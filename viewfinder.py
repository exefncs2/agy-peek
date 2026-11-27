#!/usr/bin/env python3
"""Interactive GTK4 transparent viewfinder overlay:
- Frame follows mouse cursor in real time
- Scroll wheel resizes frame
- Short left-click: instant screenshot
- Hold left button (>=0.28s): record video while held (supports follow-panning)
- Right-click or Esc: cancel
"""

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gio", "2.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from config import (  # noqa: E402
    burn_storage,
    ensure_storage_dir,
    get_meta_file,
    load_config,
    save_config,
)
from kwin_grab import KWinGrabber  # noqa: E402

HOLD_THRESHOLD_SEC = 0.28


def send_notify(title: str, body: str, cfg: dict) -> None:
    if not cfg.get("show_notify", True):
        return
    try:
        subprocess.Popen(
            ["notify-send", "-a", "Antigravity Peek", "-t", "2200", title, body],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        pass


def write_meta(cfg: dict, kind: str, path: Path, mode: str, width: int, height: int, duration: float = 0.0) -> dict:
    meta = {
        "kind": kind,
        "path": str(path),
        "mode": mode,
        "width": width,
        "height": height,
        "duration": round(duration, 2),
        "timestamp": time.time(),
    }
    with get_meta_file(cfg).open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


class ViewfinderWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application):
        super().__init__(application=app, title="agy-peek-viewfinder")
        self.cfg = load_config()
        self.grabber = KWinGrabber()

        self.box_w = max(160, int(self.cfg.get("box_width", 960)))
        self.box_h = max(120, int(self.cfg.get("box_height", 540)))
        # Ensure even dimensions for H.264 encoding
        self.box_w = (self.box_w // 2) * 2
        self.box_h = (self.box_h // 2) * 2

        self.screen_w = 1920
        self.screen_h = 1080
        self.cur_x = self.screen_w // 2
        self.cur_y = self.screen_h // 2

        self.pressing = False
        self.recording = False
        self.press_time = 0.0
        self.hold_timer_id = 0
        self.rec_start_time = 0.0
        self.rec_stop_event = threading.Event()
        self.rec_thread: threading.Thread | None = None
        self.rec_out_path: Path | None = None
        self.rec_w = 0
        self.rec_h = 0
        self.rec_frames = 0
        self.rec_error = ""
        self.size_changed = False

        # Transparent fullscreen window
        css = Gtk.CssProvider()
        css.load_from_data(
            b"window, window.background, drawingarea { background-color: rgba(0,0,0,0); background-image: none; box-shadow: none; }"
        )
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        # Read monitor size so initial allocation is always full-screen
        display = Gdk.Display.get_default()
        if display:
            monitors = display.get_monitors()
            if monitors.get_n_items() > 0:
                geo = monitors.get_item(0).get_geometry()
                self.screen_w = max(geo.width, 640)
                self.screen_h = max(geo.height, 480)
                self.cur_x = self.screen_w // 2
                self.cur_y = self.screen_h // 2

        self.set_decorated(False)
        self.set_default_size(self.screen_w, self.screen_h)

        self.area = Gtk.DrawingArea()
        self.area.set_hexpand(True)
        self.area.set_vexpand(True)
        self.area.set_draw_func(self.on_draw)
        self.set_child(self.area)

        # Pointer motion
        motion = Gtk.EventControllerMotion.new()
        motion.connect("motion", self.on_motion)
        self.area.add_controller(motion)

        # Mouse press / release
        click = Gtk.GestureClick.new()
        click.set_button(0)  # Listen to all buttons (left=1, right=3)
        click.connect("pressed", self.on_pressed)
        click.connect("released", self.on_released)
        self.area.add_controller(click)

        # Scroll wheel to resize viewfinder box
        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll.connect("scroll", self.on_scroll)
        self.area.add_controller(scroll)

        # Keyboard Esc to cancel
        key = Gtk.EventControllerKey.new()
        key.connect("key-pressed", self.on_key)
        self.add_controller(key)

        self.fullscreen()

    def get_box_rect(self) -> tuple[int, int, int, int]:
        sw = max(self.area.get_width(), 1)
        sh = max(self.area.get_height(), 1)
        self.screen_w, self.screen_h = sw, sh
        w = min(self.box_w, sw)
        h = min(self.box_h, sh)
        w = max(64, (w // 2) * 2)
        h = max(64, (h // 2) * 2)
        x = int(round(self.cur_x - w / 2))
        y = int(round(self.cur_y - h / 2))
        x = max(0, min(x, sw - w))
        y = max(0, min(y, sh - h))
        return x, y, w, h

    def on_motion(self, _ctrl, x: float, y: float) -> None:
        self.cur_x = x
        self.cur_y = y
        self.area.queue_draw()

    def on_scroll(self, _ctrl, _dx: float, dy: float) -> bool:
        if self.recording:
            return True
        factor = 0.9 if dy > 0 else 1.1
        new_w = int(round(self.box_w * factor / 2)) * 2
        new_h = int(round(self.box_h * factor / 2)) * 2
        new_w = max(160, min(new_w, self.screen_w))
        new_h = max(120, min(new_h, self.screen_h))
        self.box_w, self.box_h = new_w, new_h
        self.size_changed = True
        self.area.queue_draw()
        return True

    def on_key(self, _ctrl, keyval: int, _keycode: int, _state) -> bool:
        if keyval == Gdk.KEY_Escape:
            self.cancel_and_quit()
            return True
        return False

    def on_pressed(self, gesture: Gtk.GestureClick, _n_press: int, x: float, y: float) -> None:
        btn = gesture.get_current_button()
        if btn == 3:  # Right-click cancels
            self.cancel_and_quit()
            return
        if btn != 1:
            return
        self.cur_x = x
        self.cur_y = y
        self.pressing = True
        self.press_time = time.monotonic()
        self.hold_timer_id = GLib.timeout_add(int(HOLD_THRESHOLD_SEC * 1000), self.start_recording)
        self.area.queue_draw()

    def on_released(self, gesture: Gtk.GestureClick, _n_press: int, x: float, y: float) -> None:
        if gesture.get_current_button() != 1 or not self.pressing:
            return
        self.cur_x = x
        self.cur_y = y
        self.pressing = False
        if self.hold_timer_id:
            GLib.source_remove(self.hold_timer_id)
            self.hold_timer_id = 0

        if self.size_changed:
            self.cfg["box_width"] = self.box_w
            self.cfg["box_height"] = self.box_h
            save_config(self.cfg)

        if self.recording:
            self.stop_recording()
        else:
            self.take_photo()

    def take_photo(self) -> None:
        x, y, w, h = self.get_box_rect()
        include_ptr = bool(self.cfg.get("include_pointer", True))
        # Hide overlay first so screenshot is 100% clean
        self.set_visible(False)

        def _do_shot() -> bool:
            burn_storage(self.cfg)
            storage_dir = ensure_storage_dir(self.cfg)
            if self.cfg.get("retention") == "keep":
                out_path = storage_dir / f"peek-{time.strftime('%Y%m%d-%H%M%S')}.png"
            else:
                out_path = storage_dir / "latest.png"

            meta, data = self.grabber.grab_raw(x, y, w, h, include_cursor=include_ptr)
            im = self.grabber.raw_to_pil(meta, data)
            im.save(out_path, format="PNG", optimize=True)
            info = write_meta(self.cfg, "image", out_path, "viewfinder_shot", im.width, im.height)
            where = "記憶體" if str(storage_dir).startswith("/dev/shm/") else str(storage_dir)
            send_notify(f"已拍照 ({where})", f"{im.width}×{im.height}｜直接在 Antigravity 發問即可檢視", self.cfg)
            print(json.dumps(info, ensure_ascii=False))
            self.get_application().quit()
            return False

        GLib.timeout_add(45, _do_shot)

    def start_recording(self) -> bool:
        self.hold_timer_id = 0
        if not self.pressing:
            return False
        self.recording = True
        self.rec_start_time = time.monotonic()
        self.rec_stop_event.clear()

        x, y, w, h = self.get_box_rect()
        self.rec_w, self.rec_h = w, h

        burn_storage(self.cfg)
        storage_dir = ensure_storage_dir(self.cfg)
        if self.cfg.get("retention") == "keep":
            self.rec_out_path = storage_dir / f"peek-{time.strftime('%Y%m%d-%H%M%S')}.mp4"
        else:
            self.rec_out_path = storage_dir / "latest.mp4"

        self.rec_thread = threading.Thread(target=self._record_worker, daemon=True)
        self.rec_thread.start()
        GLib.timeout_add(100, self._tick_rec_ui)
        self.area.queue_draw()
        return False

    def _tick_rec_ui(self) -> bool:
        if not self.recording:
            return False
        self.area.queue_draw()
        return True

    def _record_worker(self) -> None:
        fps = max(4, min(30, int(self.cfg.get("record_fps", 12))))
        interval = 1.0 / fps
        include_ptr = bool(self.cfg.get("include_pointer", True))
        w, h = self.rec_w, self.rec_h

        # Grab first frame to inspect exact pixel format & dimensions
        x, y, _, _ = self.get_box_rect()
        try:
            meta, first_data = self.grabber.grab_raw(x, y, w, h, include_cursor=include_ptr)
        except Exception as e:
            self.rec_error = str(e)
            return

        actual_w = int(meta["width"])
        actual_h = int(meta["height"])
        pix_fmt = self.grabber.pix_fmt_for_ffmpeg(int(meta.get("format", 16)))

        ff_cmd = [
            "ffmpeg",
            "-y",
            "-f", "rawvideo",
            "-pix_fmt", pix_fmt,
            "-s", f"{actual_w}x{actual_h}",
            "-r", str(fps),
            "-i", "pipe:0",
            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "26",
            "-pix_fmt", "yuv420p",
            str(self.rec_out_path),
        ]
        proc = subprocess.Popen(
            ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        assert proc.stdin is not None
        frames = 0
        try:
            proc.stdin.write(first_data)
            frames += 1
            while not self.rec_stop_event.is_set():
                t0 = time.monotonic()
                # Follow mouse cursor live during recording!
                cx, cy, _, _ = self.get_box_rect()
                _, frame_data = self.grabber.grab_raw(cx, cy, actual_w, actual_h, include_cursor=include_ptr)
                if len(frame_data) == len(first_data):
                    proc.stdin.write(frame_data)
                    frames += 1
                dt = time.monotonic() - t0
                if dt < interval:
                    time.sleep(interval - dt)
        except Exception as e:
            self.rec_error = str(e)
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            proc.wait(timeout=5)
            self.rec_frames = frames
            self.rec_w = actual_w
            self.rec_h = actual_h

    def stop_recording(self) -> None:
        self.recording = False
        dur = time.monotonic() - self.rec_start_time
        self.rec_stop_event.set()
        self.set_visible(False)

        def _finish() -> None:
            if self.rec_thread:
                self.rec_thread.join(timeout=6.0)
            if self.rec_out_path and self.rec_out_path.exists() and self.rec_frames > 0:
                info = write_meta(
                    self.cfg, "video", self.rec_out_path, "viewfinder_record", self.rec_w, self.rec_h, duration=dur
                )
                where = "記憶體" if str(self.rec_out_path).startswith("/dev/shm/") else str(self.rec_out_path.parent)
                send_notify(
                    f"短片已錄妥 ({where})",
                    f"{self.rec_w}×{self.rec_h} ({dur:.1f}s, {self.rec_frames} 幀)｜直接在 Antigravity 發問即可檢視",
                    self.cfg,
                )
                print(json.dumps(info, ensure_ascii=False))
            else:
                burn_storage(self.cfg)
            GLib.idle_add(self.get_application().quit)

        threading.Thread(target=_finish, daemon=True).start()

    def cancel_and_quit(self) -> None:
        if self.hold_timer_id:
            GLib.source_remove(self.hold_timer_id)
            self.hold_timer_id = 0
        if self.recording:
            self.recording = False
            self.rec_stop_event.set()
            if self.rec_thread:
                self.rec_thread.join(timeout=3.0)
            burn_storage(self.cfg)
        self.get_application().quit()

    def on_draw(self, _area, cr: cairo.Context, width: int, height: int) -> None:
        # Clear to fully transparent
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        x, y, w, h = self.get_box_rect()

        # Draw subtle dark vignette OUTSIDE the capture box only when not recording
        if not self.recording:
            cr.set_source_rgba(0, 0, 0, 0.18)
            cr.rectangle(0, 0, width, y)
            cr.rectangle(0, y + h, width, height - (y + h))
            cr.rectangle(0, y, x, h)
            cr.rectangle(x + w, y, width - (x + w), h)
            cr.fill()

        # Draw crisp border OUTSIDE (x, y, w, h) so CaptureArea never captures the frame lines!
        border_pad = 2.0
        if self.recording:
            cr.set_source_rgba(0.98, 0.22, 0.22, 0.95)
            cr.set_line_width(3.0)
        else:
            cr.set_source_rgba(0.15, 0.85, 1.0, 0.95)
            cr.set_line_width(2.5)
        cr.rectangle(x - border_pad, y - border_pad, w + border_pad * 2, h + border_pad * 2)
        cr.stroke()

        # Corner ticks outside box
        tick = 14
        cr.set_line_width(3.5)
        bx1, by1 = x - border_pad, y - border_pad
        bx2, by2 = x + w + border_pad, y + h + border_pad
        for cx, cy, dx, dy in [
            (bx1, by1, tick, tick),
            (bx2, by1, -tick, tick),
            (bx1, by2, tick, -tick),
            (bx2, by2, -tick, -tick),
        ]:
            cr.move_to(cx, cy + dy)
            cr.line_to(cx, cy)
            cr.line_to(cx + dx, cy)
            cr.stroke()

        # HUD pill OUTSIDE top (or bottom if near top edge)
        if self.recording:
            elapsed = time.monotonic() - self.rec_start_time
            label = f"● REC {elapsed:.1f}s  ({w}×{h})  放開左鍵停止"
            bg = (0.75, 0.10, 0.10, 0.90)
        else:
            label = f"{w}×{h}  ｜  點一下拍照 · 按住錄影 · 滾輪調大小 · Esc取消"
            bg = (0.08, 0.10, 0.14, 0.85)

        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(13)
        ext = cr.text_extents(label)
        pill_w = ext.width + 18
        pill_h = 26
        pill_x = max(6, min(x, width - pill_w - 6))
        pill_y = y - pill_h - 8 if y >= pill_h + 10 else y + h + 8

        cr.set_source_rgba(*bg)
        cr.rectangle(pill_x, pill_y, pill_w, pill_h)
        cr.fill()

        cr.set_source_rgba(1, 1, 1, 0.96)
        cr.move_to(pill_x + 9, pill_y + 18)
        cr.show_text(label)


class ViewfinderApp(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="dev.antigravity.agy_peek_viewfinder",
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )

    def do_activate(self):
        win = ViewfinderWindow(self)
        win.present()


if __name__ == "__main__":
    import os
    pid_file = Path("/dev/shm/agy-peek-viewfinder.pid")
    if pid_file.exists():
        try:
            old_pid = int(pid_file.read_text().strip())
            if old_pid != os.getpid():
                cmdline = Path(f"/proc/{old_pid}/cmdline").read_text(errors="ignore")
                if "viewfinder.py" in cmdline:
                    os.kill(old_pid, 15)
        except Exception:
            pass
    pid_file.write_text(str(os.getpid()))
    try:
        app = ViewfinderApp()
        rc = app.run(sys.argv)
    finally:
        try:
            if pid_file.exists() and pid_file.read_text().strip() == str(os.getpid()):
                pid_file.unlink()
        except Exception:
            pass
    raise SystemExit(rc)
