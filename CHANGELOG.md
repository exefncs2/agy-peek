# 版本變更紀錄（Changelog）

本文件記錄 **agy-peek** 的所有重要版本更新。格式參考 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號遵循語意化版本（Semantic Versioning）。

## [v1.0.0] - 2026-12-02

正式第一版（基準線）。

### 核心功能與規格
- **純記憶體（RAM-Only）螢幕截圖與短片擷取 MCP 工具**：透過快捷鍵或即時擷取把畫面直接送入記憶體（`/dev/shm`），不落地寫入磁碟。
- **閱後即焚隱私設計**：Agent 讀取完成後自動清除記憶體中的暫存影像，降低敏感畫面外洩風險。
- **KDE Wayland 原生支援**：透過 KWin 介面擷取螢幕，支援圖片與短秒數影片檢視。
