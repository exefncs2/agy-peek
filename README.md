# agy-peek

Zero-daemon, RAM-only (**burn-after-read**) live viewfinder tool for AI coding assistants on **Linux KDE Plasma 6 (Wayland)**. Also works standalone as a lightweight screenshot/clip recorder.

> **Platform requirement**: Linux **KDE Plasma 6 on Wayland** (e.g., Bazzite, Fedora KDE, Arch KDE, SteamOS Desktop). Uses native `org.kde.KWin.ScreenShot2` for zero-popup, high-FPS area capture.

## Highlights
- **0% Idle Overhead**: No background daemon. Starts only when you press `Alt+P`, exits immediately after capture or cancel.
- **RAM-only & Burn-after-Read**: Captures go to `/dev/shm/agy-peek` (never touches SSD). After your AI assistant reads the image/clip, it immediately wipes the capture.
- **Live Cursor-Following Viewfinder (`Alt+P`)**:
  - **Move mouse**: Transparent cyan frame follows your cursor in real time (border is drawn *outside* the capture box so outputs have zero frame artifacts).
  - **Scroll wheel**: Resize the viewfinder on the fly (auto-saved).
  - **Left-click**: Instant screenshot (~8 ms via `KWin.ScreenShot2`).
  - **Hold left button (≥0.28s)**: Red `● REC` live recording (supports panning with your cursor to track moving bugs), release to finish H.264 clip.
  - **Right-click / `Esc`**: Cancel.
- **GTK4 Settings GUI (`Alt+Shift+O`)**: Configure default frame size, storage folder (RAM `/dev/shm/agy-peek` or custom disk folder for standalone use), retention mode (`burn_after_read` / TTL / keep), and recording FPS.

## Requirements
- KDE Plasma 6 (Wayland)
- `python3`, `gtk4` (`PyGObject`), `pycairo`, `Pillow`, `ffmpeg`, `spectacle`

## Quick Install
```bash
git clone https://github.com/exefncs2/agy-peek.git
cd agy-peek
chmod +x install.sh
./install.sh
```
This links `~/.local/bin/agy-peek`, `agy-peek-settings`, and `agy-peek-mcp`, registers KDE global shortcuts (`Alt+P`, `Alt+Shift+P`, `Alt+Shift+O`), and installs `SKILL.md`.

### MCP Server Setup (Recommended — 1-turn, zero file-permission prompts)
Add `agy-peek-mcp` to your MCP client config (Antigravity `~/.gemini/config/mcp_config.json`, Claude Desktop, Cursor, etc.):
```json
{
  "mcpServers": {
    "agy-peek": {
      "command": "/home/YOUR_USER/.local/bin/agy-peek-mcp",
      "args": []
    }
  }
}
```
Exposes a single tool `peek_screen` that returns the RAM image (or 3×3 chronological frame grid for clips) directly as MCP `ImageContent` and immediately burns it from RAM.
> **First-time tip**: When your MCP client prompts to allow `agy-peek/peek_screen` on first use, choose **"Yes, and always allow"** so future sessions read captures in 1 turn with zero prompts.

---

## 繁體中文簡介

零常駐、純記憶體（閱後即焚）的桌面即時取景框工具，專為 **Linux KDE Plasma 6 (Wayland)** 設計，讓 AI 助理一眼看到你的遊戲畫面、動態 Bug 或外文對話，也能在設定器切換存檔路徑單獨當輕量截圖／錄影工具使用。

- **`Alt+P`**：跳出跟隨滑鼠的透明取景框 → **滾輪**調大小、**點一下左鍵**拍照、**按住左鍵**錄影（可移動追焦）、**右鍵 / `Esc`** 取消。
- **`Alt+Shift+O`**：開啟 GTK4 設定器視窗，調整框大小、儲存位置（預設純記憶體 `/dev/shm/agy-peek`，可改存硬碟單用）、保留策略與 FPS。
- **MCP 首次授權**：初次使用 `agy-peek/peek_screen` 時，在客戶端彈窗選擇「**永遠允許（Yes, and always allow）**」，之後所有新視窗皆可 1 輪零彈窗直接看圖並閱後即焚。

## License
MIT

## Disclaimer（免責聲明）

本專案依「現況（AS IS）」提供，不附帶任何明示或默示之擔保（包括但不限於適售性、特定用途適用性或無侵權保證）。任何因檢視、編譯、測試或使用本專案所導致之直接、間接、附帶或資料遺失等損害，作者概不承擔任何法律或賠償責任。
