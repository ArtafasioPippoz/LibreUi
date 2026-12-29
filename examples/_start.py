"""What every example but the first shares: the package found beside this folder, and a program started and ended.

    --appearance light|dark|system    --style fluent_win11|macos_native    --shot picture.png (draw it and end)

Settings and log go to a temporary folder: trying an example leaves nothing behind.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from libreui.utils.qt_plugins import ensure_visible_plugins

ensure_visible_plugins()  # before any window: on a Mac the environment's plugins may be hidden from Qt

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

import libreui


def run(name: str, make: Callable[[], QWidget], **setup) -> int:
    """Set the program up, show the window *make* returns, and wait for its end."""
    options = argparse.ArgumentParser(prog=name)
    options.add_argument("--appearance", default="system", choices=("light", "dark", "system"))
    options.add_argument("--style")
    options.add_argument("--shot")
    chosen = options.parse_args()
    app = QApplication(sys.argv[:1])
    with tempfile.TemporaryDirectory() as folder:
        libreui.setup(app, name, settings_file=Path(folder) / "settings.json", log_dir=Path(folder) / "logs",
                      appearance=chosen.appearance, **setup)
        if chosen.style:
            libreui.set_appearance(app, style=chosen.style)
        window = make()
        if chosen.shot:
            window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        window.show()
        if chosen.shot:
            for _ in range(15):
                app.processEvents()
                time.sleep(0.02)
            window.grab().save(chosen.shot)
            window.close()
            result = 0
        else:
            result = app.exec()
        from libreui.logger import AppLogger

        AppLogger.reset()  # lets go of the log, so that Windows can delete the folder
    return result
