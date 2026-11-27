#!/usr/bin/env python3
"""Shared configuration and RAM storage helpers for agy-peek."""

import json
import os
import shutil
import time
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".config" / "agy-peek"
CONFIG_FILE = CONFIG_DIR / "config.json"
DEFAULT_STORAGE_DIR = "/dev/shm/agy-peek"

DEFAULT_CONFIG: dict[str, Any] = {
    "storage_dir": DEFAULT_STORAGE_DIR,  # Default RAM-only; user can change to any folder
    "mode": "viewfinder",          # viewfinder | region_release | region_confirm | fixed_center | fixed_rect | current_screen | window_under_cursor
    "box_width": 960,
    "box_height": 540,
    "custom_x": 0,
    "custom_y": 0,
    "retention": "burn_after_read",  # burn_after_read | ttl | keep
    "ttl_minutes": 5,
    "record_fps": 12,
    "record_max_width": 1280,
    "show_notify": True,
    "include_pointer": True,
}


def load_config() -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except Exception:
            pass
    return cfg


def get_storage_dir(cfg: dict[str, Any] | None = None) -> Path:
    c = cfg if cfg is not None else load_config()
    raw = str(c.get("storage_dir") or DEFAULT_STORAGE_DIR).strip()
    return Path(os.path.expanduser(raw))


def get_meta_file(cfg: dict[str, Any] | None = None) -> Path:
    return get_storage_dir(cfg) / "meta.json"


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    tmp = CONFIG_FILE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_FILE)


def ensure_storage_dir(cfg: dict[str, Any] | None = None) -> Path:
    d = get_storage_dir(cfg)
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def burn_storage(cfg: dict[str, Any] | None = None) -> None:
    """Remove transient capture files (safe even if user set a custom disk folder)."""
    d = get_storage_dir(cfg)
    if not d.exists():
        return
    if str(d).startswith("/dev/shm/"):
        shutil.rmtree(d, ignore_errors=True)
        return
    # On disk folders, only remove our known transient files so we never wipe user files
    for name in ("latest.png", "latest.mp4", "crop.png", "contact_sheet.jpg", "_raw.png", "meta.json"):
        (d / name).unlink(missing_ok=True)
    rec = d / "_rec"
    if rec.exists():
        shutil.rmtree(rec, ignore_errors=True)


def get_storage_status() -> dict[str, Any]:
    """Return status of current capture, auto-burning expired TTL captures."""
    cfg = load_config()
    meta_file = get_meta_file(cfg)
    storage_dir = get_storage_dir(cfg)
    if not meta_file.exists():
        return {"has_capture": False, "retention": cfg["retention"], "storage_dir": str(storage_dir)}

    try:
        with meta_file.open("r", encoding="utf-8") as f:
            meta = json.load(f)
    except Exception:
        burn_storage(cfg)
        return {"has_capture": False, "retention": cfg["retention"], "storage_dir": str(storage_dir)}

    media_path = Path(meta.get("path", ""))
    if not media_path.exists():
        burn_storage(cfg)
        return {"has_capture": False, "retention": cfg["retention"], "storage_dir": str(storage_dir)}

    age_sec = max(0.0, time.time() - float(meta.get("timestamp", 0)))
    retention = cfg.get("retention", "burn_after_read")
    ttl_sec = int(cfg.get("ttl_minutes", 5)) * 60

    if retention == "ttl" and age_sec > ttl_sec:
        burn_storage(cfg)
        return {"has_capture": False, "expired": True, "retention": retention, "storage_dir": str(storage_dir)}

    meta["has_capture"] = True
    meta["age_seconds"] = round(age_sec, 1)
    meta["size_bytes"] = media_path.stat().st_size
    meta["retention"] = retention
    meta["storage_dir"] = str(storage_dir)
    return meta
