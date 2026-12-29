"""The smallest program: one page, one frame, one button. Nothing shared with the other examples."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # not needed once libreui is installed

from libreui.utils.qt_plugins import ensure_visible_plugins

ensure_visible_plugins()

from PySide6.QtWidgets import QApplication, QLabel, QMainWindow

import libreui


def make_window() -> QMainWindow:
    from libreui.widgets.capsule import pill_button
    from libreui.widgets.nav_bar import NavPanel

    window = QMainWindow()
    window.setWindowTitle("Minimal")
    window.resize(360, 220)
    page = NavPanel(window)
    page.setContentsMargins(12, 12, 12, 12)
    window.count = QLabel("0", page)

    def add() -> None:
        window.count.setText(str(int(window.count.text()) + 1))

    window.add = pill_button(page, "Add one", "Count one more", add)
    page.add_widget(window.add)
    page.add_frame("Count", window.count)
    window.setCentralWidget(page)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    libreui.setup(app, "libreui-minimal")  # its settings and log: the user's folder for "libreui-minimal"
    shown = make_window()
    shown.show()
    raise SystemExit(app.exec())
