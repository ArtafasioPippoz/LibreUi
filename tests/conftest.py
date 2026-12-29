from __future__ import annotations

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "examples")]

from libreui.utils.qt_plugins import ensure_visible_plugins

ensure_visible_plugins()

import pytest
from PySide6.QtWidgets import QApplication

import libreui
from libreui.logger import AppLogger


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication(["test"])


@pytest.fixture
def program(app, tmp_path):
    """The package set up for a program of its own, its files in *tmp_path*."""
    AppLogger.reset()
    libreui.setup(app, "probe", settings_file=tmp_path / "settings.json", log_dir=tmp_path / "logs",
                  actions={"greet": {"text": "Greet", "description": "Say hello"}},
                  messages={"probe.hello": {"title": "Hello", "text": "Hello, {name}."}}, appearance="light")
    yield tmp_path
    AppLogger.reset()


@pytest.fixture
def wait_for(app):
    """Let the program run until *condition* holds; fails after *seconds*."""
    def wait(condition, seconds: float = 10.0) -> None:
        end = time.monotonic() + seconds
        while not condition():
            assert time.monotonic() < end, "it did not happen in time"
            app.processEvents()
            time.sleep(0.005)
    return wait


@pytest.fixture
def boxes(monkeypatch):
    """The message boxes shown, by their text (macOS shows no title); each is answered with ``boxes.answer`` instead of waiting."""
    from PySide6.QtWidgets import QMessageBox

    class Shown(list):
        answer = QMessageBox.StandardButton.Yes

    shown = Shown()

    def answered(box):
        shown.append(box.text())
        return shown.answer

    monkeypatch.setattr(QMessageBox, "exec", answered)
    return shown
