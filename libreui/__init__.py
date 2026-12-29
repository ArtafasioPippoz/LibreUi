"""libreui: the look, the controls and the logger of ChartLibre, for any PySide6 program.

    from PySide6.QtWidgets import QApplication
    import libreui

    app = QApplication([])
    libreui.setup(app, "MyProgram")

Call :func:`setup` once, before importing anything from ``libreui.styles`` or ``libreui.widgets``: a few sizes are
read from the constants when those are imported.
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from PySide6.QtWidgets import QApplication

__version__ = "0.3.0"
__all__ = ["connect", "set_appearance", "setup"]

#: What holds until the user chooses; None in a program with its own settings (connect): what those say, else light.
_default_appearance: str | None = "system"


def setup(
    app: QApplication,
    name: str,
    *,
    actions: Mapping[str, Mapping[str, Any]] | None = None,
    messages: Mapping[str, Mapping[str, Any]] | None = None,
    constants: Mapping[str, Any] | None = None,
    settings_file: Path | str | None = None,
    log_dir: Path | str | None = None,
    translate: Callable[[str], str] | None = None,
    appearance: str = "system",
    log_uncaught: bool = True,
) -> None:
    """Give *app* the platform's look, and the controls what they need of the program called *name*.

    *actions* and *messages* are added to the shipped ones (README: "Actions", "Messages"). The settings and the log
    go to the user's folder for *name* unless *settings_file* and *log_dir* say where. *appearance* - "light",
    "dark" or "system" - holds until the user chooses one (:func:`set_appearance`). *log_uncaught* writes the
    exceptions nothing caught, and Qt's own warnings, to the log.
    """
    global _default_appearance
    from libreui import config, i18n
    from libreui.logger import AppLogger

    config.configure(name, actions=actions, messages=messages, constants=constants)
    folder = config.user_data_dir()
    AppLogger.configure(Path(log_dir) if log_dir is not None else folder / "logs", file_name=f"{name}.log")
    config.configure(name, actions=actions, messages=messages, constants=constants,
                     settings_file=settings_file if settings_file is not None else folder / "settings.json")
    i18n.set_translator(translate)
    if log_uncaught:
        AppLogger.install_exception_hooks()
        _log_uncaught_exceptions()
    if not app.applicationName() or app.applicationName() == Path(sys.argv[0]).stem:
        app.setApplicationName(name)

    from libreui.utils import messages as shown

    shown._cache = None  # read again: this program's
    _default_appearance = appearance
    _apply(app)


def connect(
    name: str,
    *,
    settings: Callable[[], Any],
    translate: Callable[[str], str] | None = None,
    log_dir: Path | str | None = None,
    log_file: str | None = None,
) -> None:
    """For a program that has settings of its own and applies the style itself (ChartLibre): the package reads and
    writes through them (``config.connect``), instead of :func:`setup`. Light enough to be called at import."""
    global _default_appearance
    from libreui import config, i18n
    from libreui.logger import AppLogger

    _default_appearance = None
    config.connect(name, settings)
    i18n.set_translator(translate)
    if log_dir is not None:
        AppLogger.configure(Path(log_dir), file_name=log_file or f"{name}.log")


def set_appearance(app: QApplication, appearance: str | None = None, style: str | None = None) -> None:
    """Change to light, dark or system, or to another style (``styles.themes.available_app_styles``); remembered."""
    from libreui import config
    from libreui.styles.themes import CONFIG_APP_APPEARANCE, CONFIG_APP_STYLE

    for key, value in ((CONFIG_APP_APPEARANCE, appearance), (CONFIG_APP_STYLE, style)):
        if value is not None:
            config.set_value(key, value)
    _apply(app)


def _apply(app: QApplication) -> None:
    from libreui import config
    from libreui.styles.themes import CONFIG_APP_APPEARANCE, apply_platform_style

    apply_platform_style(app, appearance=config.get_value(CONFIG_APP_APPEARANCE) or _default_appearance)


_hooked = False


def _log_uncaught_exceptions() -> None:
    global _hooked
    if _hooked:
        return
    _hooked = True
    before = sys.excepthook

    def hook(kind, error, trace) -> None:
        from libreui.logger import applogger

        if issubclass(kind, Exception):  # Ctrl+C and exit are not faults
            applogger.critical("Uncaught exception", exc_info=(kind, error, trace))
        before(kind, error, trace)

    sys.excepthook = hook
