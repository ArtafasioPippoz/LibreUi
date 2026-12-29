"""The words of the controls, through the program's own translations: ``set_translator(gettext_function)``."""
from __future__ import annotations

from collections.abc import Callable

_translator: Callable[[str], str] | None = None


def set_translator(translate: Callable[[str], str] | None) -> None:
    """Every text of the package passes through *translate* from now on (None: English, as written)."""
    global _translator
    _translator = translate


def tr(message: str) -> str:
    """*message* translated. "" is left alone: gettext's translation of it is the catalogue's header."""
    return _translator(message) if _translator is not None and message else message


#: The conventional gettext alias.
_ = tr


def N_(message: str) -> str:
    """Mark *message* for the extraction of the texts; it is translated where it is shown."""
    return message
