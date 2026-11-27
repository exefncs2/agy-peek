---
name: desktop-peek
description: Use when the user asks to look at their screen, game, UI bug, or a capture from Alt+P (agy-peek).
---

# `agy-peek`

1. 執行 `agy-peek status`。
2. 若 `has_capture: true`：用 `read_file` 讀取 `path`（若為影片需要逐幀細節可跑 `agy-peek frames`，圖片放大可跑 `agy-peek crop x y w h`）。
3. **若 `retention == "burn_after_read"`，讀完必須立刻執行 `agy-peek burn`**。
4. 若 `has_capture: false` 但使用者要你直接看目前螢幕：跑 `agy-peek shot --mode current_screen`，讀完依 `retention` 執行 `agy-peek burn`。
5. 設定器指令：`agy-peek settings`（快捷鍵 `Alt+Shift+O`）。
