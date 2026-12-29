"""The plainest dialog: titled frames one under the other and a row of buttons.

``dialogs.panel_dialog`` has the ones with two panels, or that remember what was typed.
"""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from libreui.i18n import _
from libreui.styles.metrics import DIALOG_SIZES, MARGIN_DIALOG, SPACING_DEFAULT
from libreui.styles.widgets import CardFrame, TitledCard
from libreui.utils.screen_fit import fit_on_show


class CardDialog(QDialog):
    """*body* takes the frames of :meth:`add_card`, or any widget and layout; the buttons go under it.

    *size* is a name of ``DIALOG_SIZES``, a QSize, or None for the size of what is inside.
    """

    def __init__(self, parent: QWidget | None, title: str, size: str | QSize | None = "small",
                 minimum_width: int = 0) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(*MARGIN_DIALOG)
        self.root_layout.setSpacing(SPACING_DEFAULT)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(SPACING_DEFAULT)
        self.root_layout.addLayout(self.body, 1)
        self.buttons_row = QHBoxLayout()
        self.buttons_row.setSpacing(SPACING_DEFAULT)
        self.buttons_row.addStretch(1)
        self._lefts = 0  # how many widgets are at the left of the gap
        self.root_layout.addLayout(self.buttons_row)
        if minimum_width:
            self.setMinimumWidth(minimum_width)
        if size is not None:
            self.resize(DIALOG_SIZES[size] if isinstance(size, str) else size)
        fit_on_show(self)

    def add_card(self, title: str, stretch: int = 0, collapsible: bool = False) -> CardFrame:
        """A frame with its title above; the frame is returned, to be filled."""
        titled = TitledCard(self, title, collapsible=collapsible)
        self.body.addWidget(titled, stretch)
        if stretch:
            titled.layout().setStretchFactor(titled.card, 1)
        return titled.card

    def add_button(self, text: str, clicked: Callable[..., object] | None = None, primary: bool = False,
                   destructive: bool = False, danger: bool = False, left: bool = False,
                   tooltip: str = "") -> QPushButton:
        """A button at the right, or (*left*) at the left for what is beside the point; Return presses the *primary*.

        Two reds: *danger*, red words, leads to taking something away and asks first; *destructive*, solid red,
        does it.
        """
        button = QPushButton(text, self)
        button.setAutoDefault(False)
        if tooltip:
            button.setToolTip(tooltip)
        if primary:
            button.setProperty("primary", True)
            button.setDefault(True)
        if destructive:
            button.setProperty("destructive", True)
        if danger:
            button.setProperty("danger", True)
        if clicked is not None:
            button.clicked.connect(clicked)
        if left:
            self.add_left(button)
        else:
            self.buttons_row.addWidget(button)
        return button

    def add_left(self, widget: QWidget) -> QWidget:
        """Any widget in the row of buttons, at the left, after the ones already there."""
        self.buttons_row.insertWidget(self._lefts, widget)
        self._lefts += 1
        return widget

    def add_cancel(self, text: str | None = None) -> QPushButton:
        return self.add_button(text or _("Cancel"), self.reject)

    def add_close(self) -> QPushButton:
        return self.add_button(_("Close"), self.reject, primary=True)

    def add_ok(self, text: str | None = None, destructive: bool = False) -> QPushButton:
        return self.add_button(text or _("OK"), self.accept, primary=not destructive, destructive=destructive)
