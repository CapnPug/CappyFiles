#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from PySide6.QtCore import QCoreApplication, QObject, Slot, ClassInfo
from PySide6.QtDBus import QDBusConnection

LAUNCHER = str(Path(__file__).resolve().with_name("launch.sh"))


def uri_to_folder(uri: str) -> str:
    parsed = urlparse(uri)
    if parsed.scheme == "file":
        path = unquote(parsed.path)
    else:
        path = uri
    if not path:
        return str(Path.home())
    if os.path.isdir(path):
        return path
    parent = os.path.dirname(path)
    if os.path.isdir(parent):
        return parent
    return str(Path.home())


def open_folders(uris: list[str]) -> None:
    folders = list(dict.fromkeys(uri_to_folder(u) for u in uris))
    if not folders:
        folders = [str(Path.home())]
    for folder in folders:
        subprocess.Popen(
            [LAUNCHER, folder],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


@ClassInfo({"D-Bus Interface": "org.freedesktop.FileManager1"})
class FileManager1(QObject):
    @Slot("QStringList", str)
    def ShowFolders(self, uris, startup_id):
        open_folders(list(uris))

    @Slot("QStringList", str)
    def ShowItems(self, uris, startup_id):
        open_folders(list(uris))

    @Slot("QStringList", str)
    def ShowItemProperties(self, uris, startup_id):
        open_folders(list(uris))


def main() -> int:
    app = QCoreApplication(sys.argv)
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        sys.stderr.write("Failed to connect to D-Bus session bus\n")
        return 1

    service = FileManager1()
    if not bus.registerObject(
        "/org/freedesktop/FileManager1",
        service,
        QDBusConnection.RegisterOption.ExportAllSlots,
    ):
        sys.stderr.write("Failed to register /org/freedesktop/FileManager1\n")
        return 1

    if not bus.registerService("org.freedesktop.FileManager1"):
        sys.stderr.write("Failed to claim org.freedesktop.FileManager1\n")
        return 1

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
