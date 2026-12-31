"""The package on its own: no ChartLibre, no file written before setup, settings and log where they were asked for."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import libreui

ROOT = Path(__file__).resolve().parent.parent


def test_every_module_is_imported_without_chartlibre_and_writes_nothing(tmp_path) -> None:
    code = ("import sys, importlib, pkgutil, libreui\n"
            "for m in pkgutil.walk_packages(libreui.__path__, 'libreui.'):\n"
            "    try: importlib.import_module(m.name)\n"
            "    except ModuleNotFoundError as e:\n"
            "        if e.name != 'matplotlib': raise\n"
            "assert not [m for m in sys.modules if m == 'app' or m.startswith('app.')]\n"
            "from libreui import logger; assert logger.LOG_FILE is None\n"
            "import logging; assert logging.getLoggerClass() is logging.Logger\n")
    home = tmp_path / "home"
    home.mkdir()


    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=tmp_path, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(ROOT), "HOME": str(home), "MPLCONFIGDIR": str(tmp_path)})
    assert done.returncode == 0, done.stderr
    assert not list(home.rglob("*libreui*"))


def test_the_log_goes_to_the_programs_folder_and_names_the_caller(program) -> None:
    from libreui import logger

    class Engine:
        def start(self) -> None:
            logger.applogger.warning("No fuel in %s", "tank 1")

    Engine().start()
    assert logger.LOG_FILE == program / "logs" / "probe.log"
    assert "Engine.start | No fuel in tank 1" in logger.LOG_FILE.read_text(encoding="utf-8")
    with pytest.raises(logger.LoggedError, match="stop 3"):
        logger.applogger.error("stop %d", 3, raise_error=True)
    logger.clear_log_file()
    assert logger.LOG_FILE.read_text(encoding="utf-8") == ""


def test_an_uncaught_exception_is_logged(program) -> None:
    from libreui import logger

    try:
        raise ValueError("lost")
    except ValueError as error:
        sys.excepthook(type(error), error, error.__traceback__)
    assert "ValueError: lost" in logger.LOG_FILE.read_text(encoding="utf-8")


def test_settings_are_kept_and_a_damaged_file_is_set_aside(program) -> None:
    from libreui import config

    path = program / "settings.json"
    config.set_section("window_geometry", {"main": [1, 2]})
    config.configure("probe", settings_file=path)
    assert config.get_section("window_geometry") == {"main": [1, 2]}
    path.write_text("{broken", encoding="utf-8")
    config.configure("probe", settings_file=path)
    config.set_value("a", 1)
    assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1}
    assert (program / "settings.json.damaged").read_text(encoding="utf-8") == "{broken"


def test_the_look_changes_and_is_remembered(app, program) -> None:
    import libreui
    from libreui import config
    from libreui.styles.icons import theme_is_dark

    assert app.styleSheet() and not theme_is_dark()
    libreui.set_appearance(app, "dark")
    assert theme_is_dark() and config.get_value("app_appearance") == "dark"
    light = app.styleSheet()
    libreui.set_appearance(app, "light", style="fluent_win11")
    assert not theme_is_dark() and app.styleSheet() != light


def test_actions_messages_and_translations_are_the_programs(program) -> None:
    from libreui import i18n
    from libreui.styles.style import action_presentation
    from libreui.utils.messages import message

    assert action_presentation("greet")[1:] == ("Greet", "Say hello")
    assert action_presentation("save")[1] == "Save"  # the shipped ones stay
    assert message("probe.hello").translated(name="Ada") == ("Hello", "Hello, Ada.")
    i18n.set_translator(lambda text: {"Greet": "Saluta"}.get(text, text))
    try:
        assert action_presentation("greet")[1] == "Saluta"
    finally:
        i18n.set_translator(None)


def test_a_program_may_keep_its_own_settings(program) -> None:
    from types import SimpleNamespace

    import libreui
    from libreui import config, i18n
    from libreui.styles.catalogue import action

    kept = {"actions": {"greet": {"text": "Greet"}}}
    host = SimpleNamespace(get_section=lambda name, default=None: kept.get(name, default or {}),
                           set_section=kept.__setitem__, get_constant=lambda name, default=None: default,
                           get_value=lambda name, default=None: kept.get(name, default), set_value=kept.__setitem__,
                           user_cache_dir=lambda: program)
    try:
        libreui.connect("host", settings=lambda: host, translate=str.upper)
        config.set_value("a", 1)
        config.set_section("b", {"c": 2})
        assert kept["a"] == 1 and config.get_section("b") == {"c": 2} and config.user_cache_dir() == program
        assert action("greet").translated_text() == "GREET" and config.app_name() == "host"
        assert not (program / "settings.json").exists()
    finally:
        i18n.set_translator(None)
        config.configure("probe")


def test_no_widget_is_collected_while_the_style_changes(app, program) -> None:
    """Qt was still to dress them: the program crashed."""
    import gc

    from PySide6.QtWidgets import QWidget

    seen = []

    class Watch(QWidget):
        def changeEvent(self, event) -> None:  # noqa: N802 - Qt override
            seen.append(gc.isenabled())
            super().changeEvent(event)

    watch = Watch()
    watch.show()
    seen.clear()
    libreui.set_appearance(app, "dark")
    assert seen and not any(seen) and gc.isenabled()
    watch.close()


def test_the_page_symbols_are_not_the_macs_alone(monkeypatch) -> None:
    """Windows and Linux showed the older line drawings for Figure, Axis, Series and Animation."""
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from libreui.styles import icons
    from libreui.widgets import inspector

    _app = QApplication.instance() or QApplication([])
    asked: list[str] = []
    monkeypatch.setattr(icons, "_MAC_LOOK", False)
    monkeypatch.setattr(inspector, "page_symbol", lambda kind: asked.append(kind) or QIcon())
    control = inspector.SegmentedControl()
    control.add_segment("Figure", icon="figure")
    control.resize(80, 36)
    control.grab()
    assert "figure" in asked


def test_a_program_without_the_symbols_gets_the_line_drawings(monkeypatch) -> None:
    from PySide6.QtWidgets import QApplication

    from libreui import SVG
    from libreui.styles.icons import page_symbol

    _app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(SVG, "MAC_SYMBOLS", {})
    assert page_symbol("axis").isNull() and page_symbol("series").isNull()
    assert not page_symbol("figure").isNull()


@pytest.mark.parametrize("editable", [False, True])
def test_a_combo_box_list_is_never_see_through(program, app, editable) -> None:
    """In a style that draws no menu panel for it (Windows' own) the window under it showed through the list."""
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QImage, QRegion
    from PySide6.QtWidgets import QComboBox, QProxyStyle, QStyle, QStyleFactory, QWidget

    class NoPanel(QProxyStyle):
        def styleHint(self, hint, option=None, widget=None, data=None) -> int:
            if hint == QStyle.StyleHint.SH_ComboBox_Popup:
                return 0
            return super().styleHint(hint, option, widget, data)

    combo = QComboBox()
    style = NoPanel(QStyleFactory.create("Fusion"))
    style.setParent(combo)
    combo.setStyle(style)
    combo.setEditable(editable)
    combo.addItems(["INTEGER", "REAL", "TEXT"])
    combo.show()
    combo.showPopup()
    app.processEvents()
    card = combo.view().parentWidget()
    image = QImage(card.size(), QImage.Format.Format_ARGB32)
    image.fill(0)
    card.render(image, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
    combo.hidePopup()
    assert image.pixelColor(card.width() // 2, card.height() // 2).alpha() == 255
