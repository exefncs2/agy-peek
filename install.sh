#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
KGA_DIR="$HOME/.local/share/kglobalaccel"
SKILL_DIR="$HOME/.gemini/config/skills/desktop-peek"

mkdir -p "$BIN_DIR" "$APP_DIR" "$KGA_DIR" "$SKILL_DIR"

chmod +x "$REPO_DIR/agy-peek" "$REPO_DIR/agy-peek-settings" "$REPO_DIR/agy-peek-mcp" "$REPO_DIR/viewfinder.py"
ln -sf "$REPO_DIR/agy-peek" "$BIN_DIR/agy-peek"
ln -sf "$REPO_DIR/agy-peek-settings" "$BIN_DIR/agy-peek-settings"
ln -sf "$REPO_DIR/agy-peek-mcp" "$BIN_DIR/agy-peek-mcp"

cat > "$APP_DIR/agy-peek-shot.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Antigravity Peek (拍照)
Comment=即時取景框拍照／長按錄影暫存至記憶體
Exec=$BIN_DIR/agy-peek shot
Icon=camera-photo
Terminal=false
NoDisplay=true
X-KDE-GlobalAccel-CommandShortcut=true
X-KDE-Shortcuts=Alt+P
EOF

cat > "$APP_DIR/agy-peek-record.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Antigravity Peek (錄短片)
Comment=框選錄製短片暫存至記憶體
Exec=$BIN_DIR/agy-peek record
Icon=camera-video
Terminal=false
NoDisplay=true
X-KDE-GlobalAccel-CommandShortcut=true
X-KDE-Shortcuts=Alt+Shift+P
EOF

cat > "$APP_DIR/agy-peek-settings.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Antigravity Peek 設定器
Comment=調整取景框大小、儲存位置與閱後即焚設定
Exec=$BIN_DIR/agy-peek-settings
Icon=preferences-desktop-display
Terminal=false
Categories=Utility;
X-KDE-GlobalAccel-CommandShortcut=true
X-KDE-Shortcuts=Alt+Shift+O
EOF

ln -sf "$APP_DIR/agy-peek-shot.desktop" "$KGA_DIR/agy-peek-shot.desktop"
ln -sf "$APP_DIR/agy-peek-record.desktop" "$KGA_DIR/agy-peek-record.desktop"
ln -sf "$APP_DIR/agy-peek-settings.desktop" "$KGA_DIR/agy-peek-settings.desktop"

if command -v kwriteconfig6 >/dev/null 2>&1; then
  kwriteconfig6 --file kglobalshortcutsrc --group "services" --group "agy-peek-shot.desktop" --key "_launch" "Alt+P"
  kwriteconfig6 --file kglobalshortcutsrc --group "services" --group "agy-peek-record.desktop" --key "_launch" "Alt+Shift+P"
  kwriteconfig6 --file kglobalshortcutsrc --group "services" --group "agy-peek-settings.desktop" --key "_launch" "Alt+Shift+O"
fi

if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental 2>/dev/null || true
fi

cp "$REPO_DIR/SKILL.md" "$SKILL_DIR/SKILL.md"

echo "Installed agy-peek successfully."
echo "Shortcuts: Alt+P (viewfinder shot/hold-record) | Alt+Shift+P (region record) | Alt+Shift+O (settings)"
