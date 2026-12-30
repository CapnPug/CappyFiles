#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/cappyfiles"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
SVG_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
PNG_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is required. Install Python 3.10+ using your distro's package manager." >&2
    exit 1
fi

echo "==> Installing Cappy Files to $INSTALL_DIR"
mkdir -p "$INSTALL_DIR/app" "$BIN_DIR" "$APPS_DIR" "$SVG_DIR" "$PNG_DIR"

cp "$REPO_DIR/app/Cappy.py" "$INSTALL_DIR/app/Cappy.py"
cp "$REPO_DIR/app/cappy-logo.svg" "$INSTALL_DIR/app/cappy-logo.svg"
cp "$REPO_DIR/app/cappy-scan" "$INSTALL_DIR/app/cappy-scan"
cp "$REPO_DIR/app/libcappy-glass.so" "$INSTALL_DIR/app/libcappy-glass.so"
cp "$REPO_DIR/launch.sh" "$INSTALL_DIR/launch.sh"
cp "$REPO_DIR/filemanager1_service.py" "$INSTALL_DIR/filemanager1_service.py"
cp "$REPO_DIR/requirements.txt" "$INSTALL_DIR/requirements.txt"
chmod +x "$INSTALL_DIR/app/Cappy.py" "$INSTALL_DIR/app/cappy-scan" "$INSTALL_DIR/launch.sh" "$INSTALL_DIR/filemanager1_service.py"

echo "==> Setting up Python virtual environment and installing PySide6-Essentials"
if [ ! -d "$INSTALL_DIR/venv" ]; then
    python3 -m venv "$INSTALL_DIR/venv"
fi
"$INSTALL_DIR/venv/bin/pip" install --upgrade pip >/dev/null
"$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"

echo "==> Installing launcher and desktop integration"
ln -sf "$INSTALL_DIR/launch.sh" "$BIN_DIR/cappyfiles"
cp "$REPO_DIR/assets/org.cappyfiles.CappyFiles.svg" "$SVG_DIR/org.cappyfiles.CappyFiles.svg"
cp "$REPO_DIR/assets/org.cappyfiles.CappyFiles.png" "$PNG_DIR/org.cappyfiles.CappyFiles.png"
sed "s|@LAUNCHER@|$INSTALL_DIR/launch.sh|g" \
    "$REPO_DIR/assets/org.cappyfiles.CappyFiles.desktop.in" \
    > "$APPS_DIR/org.cappyfiles.CappyFiles.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
fi

echo ""
echo "Done! Launch Cappy Files from your application menu or run:"
echo "  cappyfiles"
if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
    echo ""
    echo "Note: $BIN_DIR is not currently in your PATH. Add it to your shell config or run:"
    echo "  $INSTALL_DIR/launch.sh"
fi
