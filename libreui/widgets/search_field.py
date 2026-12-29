"""A search field whose X can also clear what is filtered elsewhere.

For a plain search ``styles.style.dress_search_field`` is enough: its X empties the text, and is there only with one.
"""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QLineEdit, QWidget

from libreui.styles.icons import load_icon, mac_look
from libreui.styles.widgets import repolish_widget


class FilterSearchField(QLineEdit):
    """A lens, the words, and an X while there is a text or :meth:`set_filtered` said that a filter is on.

    The X only sends *cleared*: the program takes away the search and the filters together. *icons* gives the lens
    and the X, by the keys "search_functions" and "clear", to a program that draws its own.
    """

    cleared = Signal()

    def __init__(self, placeholder: str = "", clear_tooltip: str = "", parent: QWidget | None = None, *,
                 icons: Callable[[str], QIcon] = load_icon) -> None:
        super().__init__(parent)
        self.setObjectName("catalogSearchField")  # the look of every search field
        self.setPlaceholderText(placeholder)
        self._icon_for = icons
        self._lens = self.addAction(QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        self._clear = self.addAction(QIcon(), QLineEdit.ActionPosition.TrailingPosition)
        self._clear.setToolTip(clear_tooltip)
        self._clear.triggered.connect(self.cleared.emit)
        self._filtered = False
        self.textChanged.connect(self._show_clear)
        self.refresh_icons()
        self._show_clear()

    def refresh_icons(self) -> None:
        """After a change of theme or style."""
        if bool(self.property("capsule")) != mac_look():
            self.setProperty("capsule", mac_look())
            repolish_widget(self)
        self._lens.setIcon(self._icon_for("search_functions"))
        self._clear.setIcon(self._icon_for("clear"))

    def set_filtered(self, on: bool) -> None:
        """Filters are on elsewhere: the X stays, with no text too."""
        self._filtered = on
        self._show_clear()

    def _show_clear(self, *_args: object) -> None:
        self._clear.setVisible(bool(self.text()) or self._filtered)
