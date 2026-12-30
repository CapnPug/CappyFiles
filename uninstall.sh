#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/cappyfiles"
BIN_LINK="$HOME/.local/bin/cappyfiles"
DESKTOP_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/applications/org.cappyfiles.CappyFiles.desktop"
SVG_ICON="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps/org.cappyfiles.CappyFiles.svg"
PNG_ICON="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps/org.cappyfiles.CappyFiles.png"

rm -rf "$INSTALL_DIR" "$BIN_LINK" "$DESKTOP_FILE" "$SVG_ICON" "$PNG_ICON"
echo "Cappy Files has been removed. User preferences in ~/.config/cappy-preview were left intact."
