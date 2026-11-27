#!/usr/bin/env python3
"""Fast zero-popup Wayland area capture via org.kde.KWin.ScreenShot2."""

import os
import threading
from typing import Tuple

import gi
from PIL import Image

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

# Qt QImage::Format enum values
_RGBA_FORMATS = {16, 17, 18}  # RGBX8888, RGBA8888, RGBA8888_Premultiplied
_BGRA_FORMATS = {4, 5, 6}     # RGB32, ARGB32, ARGB32_Premultiplied


class KWinGrabber:
    def __init__(self) -> None:
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    def grab_raw(self, x: int, y: int, w: int, h: int, include_cursor: bool = True) -> Tuple[dict, bytes]:
        r_fd, w_fd = os.pipe()
        chunks: list[bytes] = []

        def _reader() -> None:
            try:
                while True:
                    buf = os.read(r_fd, 1024 * 1024)
                    if not buf:
                        break
                    chunks.append(buf)
            finally:
                os.close(r_fd)

        th = threading.Thread(target=_reader, daemon=True)
        th.start()

        fd_list = Gio.UnixFDList.new()
        idx = fd_list.append(w_fd)
        os.close(w_fd)

        opts = {"include-cursor": GLib.Variant("b", bool(include_cursor))}
        res, _ = self.bus.call_with_unix_fd_list_sync(
            "org.kde.KWin",
            "/org/kde/KWin/ScreenShot2",
            "org.kde.KWin.ScreenShot2",
            "CaptureArea",
            GLib.Variant("(iiuua{sv}h)", (int(x), int(y), int(w), int(h), opts, idx)),
            None,
            Gio.DBusCallFlags.NONE,
            3000,
            fd_list,
            None,
        )
        fd_list = None
        th.join(timeout=2.5)
        meta = res.unpack()[0]
        return meta, b"".join(chunks)

    @staticmethod
    def pix_fmt_for_ffmpeg(qt_format: int) -> str:
        if qt_format in _BGRA_FORMATS:
            return "bgr0"
        return "rgb0"

    @staticmethod
    def raw_to_pil(meta: dict, data: bytes) -> Image.Image:
        w = int(meta["width"])
        h = int(meta["height"])
        stride = int(meta.get("stride", w * 4))
        fmt = int(meta.get("format", 16))
        if fmt in _BGRA_FORMATS:
            return Image.frombytes("RGB", (w, h), data, "raw", "BGRX", stride, 1)
        return Image.frombytes("RGB", (w, h), data, "raw", "RGBX", stride, 1)
