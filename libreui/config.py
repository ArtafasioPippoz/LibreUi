"""What the controls ask of a program: its name, its catalogue of actions and messages, and its settings.

Two halves in one place, read alike. The *catalogue* - "actions", "messages", "constants" - is given to
``libreui.setup`` and never written; the *settings* are one JSON file, which holds what the user chose (the style,
the window's geometry, which sections are open). With no settings file they last as long as the program runs.
"""
from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from libreui.logger import applogger

CATALOGUE_SECTIONS = ("actions", "messages", "constants")


def _defaults() -> dict[str, dict[str, Any]]:
    shipped = json.loads((Path(__file__).with_name("defaults.json")).read_text(encoding="utf-8"))
    return {name: dict(shipped.get(name, {})) for name in CATALOGUE_SECTIONS}


_name = "libreui"
_catalogue = _defaults()
_settings: dict[str, Any] = {}
_settings_file: Path | None = None


#: A program with settings of its own (connect): what gives the object that has them, called at the first use.
_host: Callable[[], Any] | None = None


def connect(name: str, host: Callable[[], Any]) -> None:
    """Read and write through the program's own settings instead of this module's.

    *host* returns the object - a module will do - with ``get_section``, ``set_section``, ``get_constant``,
    ``get_value``, ``set_value`` and ``user_cache_dir``, as they are here. It is called when something is first asked,
    so that object may itself use ``libreui.logger``.
    """
    global _name, _host
    _name, _host = name, host


def configure(name: str, *, actions: Mapping[str, Mapping[str, Any]] | None = None,
              messages: Mapping[str, Mapping[str, Any]] | None = None,
              constants: Mapping[str, Any] | None = None, settings_file: Path | str | None = None) -> None:
    """Name the program, add its catalogue to the shipped one (its entries win) and read its settings."""
    global _name, _catalogue, _settings, _settings_file, _host
    _name, _host = name, None
    _catalogue = _defaults()
    for section, entries in zip(CATALOGUE_SECTIONS, (actions, messages, constants)):
        _catalogue[section].update(entries or {})
    _settings_file = Path(settings_file) if settings_file is not None else None
    _settings = _read(_settings_file)


def _read(path: Path | None) -> dict[str, Any]:
    if path is None or not path.exists():
        return {}
    try:
        read = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(read, dict):
            return read
        raise ValueError("not a JSON object")
    except (OSError, ValueError):
        applogger.exception("The settings could not be read: %s", path)
    try:  # kept, not written over by the next setting saved
        path.replace(path.with_name(path.name + ".damaged"))
    except OSError:
        applogger.exception("The damaged settings could not be set aside: %s", path)
    return {}


def _save() -> None:
    if _settings_file is None:
        return
    partial = _settings_file.with_name(_settings_file.name + ".partial")
    try:
        _settings_file.parent.mkdir(parents=True, exist_ok=True)
        partial.write_text(json.dumps(_settings, indent=2, ensure_ascii=False), encoding="utf-8")
        partial.replace(_settings_file)  # whole or not at all
    except (OSError, TypeError, ValueError):
        applogger.exception("The settings could not be saved: %s", _settings_file)


def app_name() -> str:
    return _name


def get_section(name: str, default: dict[str, Any] | None = None) -> dict[str, Any]:
    """One section: the catalogue's own object, or a copy of the settings'."""
    if _host is not None:
        return _host().get_section(name, default)
    if name in _catalogue:
        return _catalogue[name]
    value = _settings.get(name)
    return dict(value) if isinstance(value, dict) else dict(default or {})


def set_section(name: str, value: Mapping[str, Any]) -> None:
    if _host is not None:
        _host().set_section(name, value)
        return
    set_value(name, dict(value))


def get_constant(name: str, default: Any = None) -> Any:
    if _host is not None:
        return _host().get_constant(name, default)
    return _catalogue["constants"].get(name, default)


def get_value(name: str, default: Any = None) -> Any:
    if _host is not None:
        return _host().get_value(name, default)
    return _settings.get(name, default)


def set_value(name: str, value: Any) -> None:
    """Keep one setting, and write the file."""
    if _host is not None:
        _host().set_value(name, value)
        return
    _settings[name] = value
    _save()


def _user_dir(mac: str, windows: str, variable: str, other: str) -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / mac
    if sys.platform == "win32":
        return Path(os.environ.get(windows) or Path.home() / "AppData" / "Local")
    return Path(os.environ.get(variable) or Path.home() / other)


def user_data_dir() -> Path:
    """The program's folder for its settings and its log."""
    return _user_dir("Application Support", "APPDATA", "XDG_CONFIG_HOME", ".config") / _name


def user_cache_dir() -> Path:
    """The program's folder for what can always be made again (the SF Symbols already drawn)."""
    if _host is not None:
        return _host().user_cache_dir()
    return _user_dir("Caches", "LOCALAPPDATA", "XDG_CACHE_HOME", ".cache") / _name


def mplstyles_dir() -> Path | None:
    """The folder of the program's matplotlib styles: its settings' ``MPLSTYLES_DIR`` (connect), if they have one."""
    folder = getattr(_host(), "MPLSTYLES_DIR", None) if _host is not None else None
    return Path(folder) if folder is not None else None
