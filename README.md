<p align="center">
  <img src="assets/org.cappyfiles.CappyFiles.svg" alt="Cappy Files logo" width="96" height="96">
</p>

<h1 align="center">Cappy Files</h1>

<p align="center">
  <strong>An open source file explorer for all Linux distros and dual booters.</strong><br>
  Made by <a href="https://github.com/CapnPug">CapnPug</a>.
</p>

<p align="center">
  <a href="https://github.com/CapnPug/CappyFiles/releases/latest">
    <img src="https://img.shields.io/github/v/release/CapnPug/CappyFiles?label=AppImage&color=1768b5" alt="Latest AppImage release">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  </a>
  <img src="https://img.shields.io/badge/Platform-Linux%20x86__64-informational" alt="Linux x86_64">
</p>

---

Cappy Files is an open source, modern file explorer designed for **all Linux distros and dual booters**. It pairs a clean, Windows 11-inspired desktop workflow with clear, instant visibility into both your Linux and Windows (`NTFS` / `exFAT` / `BitLocker`) drives.

## Features

- **Built for Dual Booters ("This PC" view):** Easily browse Linux drives alongside Windows `NTFS`, `exFAT`, and `BitLocker` partitions without digging through raw mount paths.
- **Customizable Themes & Liquid Glass:** Switch between **Midnight**, **Graphite**, **Daylight**, **Latte**, **Forest**, **Liquid Glass**, **Violet**, or follow your **System** theme.
- **Fast Directory Scanning:** Ships with the `cappy-scan` native helper for quick folder size analysis, plus an optional `libcappy-glass.so` helper for translucent glass styling.
- **Modern File Management:** Grid and List views, sorting, search, hidden files (`Ctrl+H`), copy/cut/paste/drag-and-drop with cancelable transfers, Recycle Bin restore, and customizable sidebar shortcuts.
- **Desktop Integration:** Works with `xdg-open`/MIME associations, includes a `.desktop` launcher, and provides an `org.freedesktop.FileManager1` D-Bus service (`filemanager1_service.py`).
- **Safe Defaults:** Protects against accidentally launching generic executable/AppImage files via wrong default associations.

---

## Install

### Option 1: Portable AppImage (Recommended — Works on Any Linux Distro)

No Python setup required.

1. Download `CappyFiles-x86_64.AppImage` from the **[latest GitHub Release](https://github.com/CapnPug/CappyFiles/releases/latest)**.
2. Make it executable and run it:

```bash
chmod +x CappyFiles-x86_64.AppImage
./CappyFiles-x86_64.AppImage
```

> **No `libfuse2` on your distro?** Run it with:
> ```bash
> ./CappyFiles-x86_64.AppImage --appimage-extract-and-run
> ```

---

### Option 2: Install from Source (`install.sh`)

Requires **Python 3.10+** with `venv` support (`python3-venv` on Debian/Ubuntu if not already installed).

```bash
git clone https://github.com/CapnPug/CappyFiles.git
cd CappyFiles
./install.sh
```

This creates an isolated virtual environment at `~/.local/share/cappyfiles/venv`, installs `PySide6-Essentials`, adds the `cappyfiles` launcher to `~/.local/bin/cappyfiles`, and registers the desktop icon and app menu entry.

To uninstall later:

```bash
./uninstall.sh
```

---

## Repository Contents

| Path | Description |
| --- | --- |
| `app/Cappy.py` | Main PySide6 application |
| `app/cappy-scan` | Prebuilt `x86_64` native directory scanner helper |
| `app/libcappy-glass.so` | Prebuilt `x86_64` native helper library for glass/blur effects |
| `app/cappy-logo.svg` | In-app vector logo |
| `filemanager1_service.py` | `org.freedesktop.FileManager1` D-Bus service |
| `launch.sh` | Portable launcher script |
| `install.sh` / `uninstall.sh` | One-command user installer and uninstaller |
| `assets/` | Desktop entry template and SVG/PNG icons |

> **Note:** `app/cappy-scan` and `app/libcappy-glass.so` are currently included as prebuilt `x86_64` Linux ELF binaries.

---

## Troubleshooting

- **Read-only Windows NTFS partitions:** If Windows Fast Startup or hibernation is enabled, Linux mounts NTFS read-only to prevent data loss. Boot into Windows and disable Fast Startup (or perform a full shutdown with `shutdown /s /f /t 0`).
- **Missing icons or system tray behavior:** Cappy Files uses standard XDG icon themes from `/usr/share/icons` and `~/.local/share/icons` along with the bundled SVG logo.
- **Preferences location:** User settings are stored at `~/.config/cappy-preview/preferences.json`.

---

## Author & License

Created by **CapnPug**.  
Released under the [MIT License](LICENSE).
