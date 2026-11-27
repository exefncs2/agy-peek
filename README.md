# agy-peek

零常駐、純記憶體（閱後即焚）的桌面即時取景框工具，讓 AI 助理一眼看到你的遊戲畫面、動態 Bug 或外文對話，也能單獨當輕量截圖／錄影工具使用。

## 適用環境
- **Linux KDE Plasma 6 (Wayland)**（如 Bazzite、Fedora KDE、Arch KDE、SteamOS 桌面模式）
- 系統需求：`python3`、`gtk4` (`PyGObject`)、`pycairo`、`Pillow`、`ffmpeg`、`spectacle`

## 特色與操作
- **零常駐耗能**：平常 0% CPU / 0 MB RAM，按下快捷鍵才啟動，拍完／取消立刻退出。
- **`Alt+P`（即時跟隨滑鼠取景框）**：
  - 移動滑鼠：青色框即時跟隨（框線畫在擷取區域外側，成品無框線）。
  - 滾輪上下：即時調整取景框大小並自動記住。
  - **點一下左鍵**：瞬間拍照（走 `KWin.ScreenShot2`，零彈窗）。
  - **按住左鍵不放**：紅框即時錄影（支援移動滑鼠追焦跟拍），放開即停。
  - 右鍵 / `Esc`：取消。
- **`Alt+Shift+O`（設定器視窗）**：調整預設框大小、儲存位置（預設 `/dev/shm/agy-peek` 純記憶體，可改存硬碟單用）、保留策略（閱後即焚／暫留 N 分鐘／永久保留）與錄影 FPS。

## 安裝
```bash
chmod +x install.sh
./install.sh
```
安裝完成後會自動建立 `~/.local/bin/agy-peek`、KDE 全域快捷鍵與 `~/.gemini/config/skills/desktop-peek/SKILL.md`。
