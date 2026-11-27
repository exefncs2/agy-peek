---
name: desktop-peek
description: Use when the user asks to look at their screen, game, UI bug, foreign text, or a RAM-only capture taken via Alt+P (agy-peek) on KDE Plasma 6 Wayland.
license: MIT
---

# `agy-peek`

1. Run `agy-peek status`.
2. If `has_capture: true`: read `path` via `read_file` (for videos needing frame-by-frame inspection, run `agy-peek frames`; for zooming into small text on images, run `agy-peek crop x y w h`).
3. **If `retention == "burn_after_read"`, immediately run `agy-peek burn` after reading.**
4. If `has_capture: false` and the user asks you to look at the current screen directly: run `agy-peek shot --mode current_screen`, read the image, and run `agy-peek burn` according to `retention`.
5. Settings GUI command: `agy-peek settings` (shortcut `Alt+Shift+O`).
