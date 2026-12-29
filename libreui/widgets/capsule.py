"""The rounded group of small buttons every bar of the window is made of, and the buttons it holds.

One look and one size for the chart's tools, the tables' toolbar, "previous, next", the zoom and the editor of a
table: the style sheets draw them by their object names, which are given here and nowhere else.
"""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QToolButton, QWidget

from libreui.widgets.sf_widgets import CAPSULE_HEIGHT

#: A button in a capsule; the split ones, with a menu beside, are wider.
BUTTON_SIDE = 28
SPLIT_BUTTON_WIDTH = 46


def bar_button(parent: QWidget, icon: QIcon, tooltip: str, clicked: Callable[[], object] | None = None, *,
               icon_size: int = 18, side: int = BUTTON_SIDE, split: bool = False) -> QToolButton:
    """A small icon button of a bar; *split*, with room for the menu at its side."""
    button = QToolButton(parent)
    button.setObjectName("chartToolButton")
    button.setIcon(icon)
    button.setIconSize(QSize(icon_size, icon_size))
    # Fixed, not left to the sheet: a style without the capsule's rule would stretch or squeeze it.
    button.setFixedSize(SPLIT_BUTTON_WIDTH if split else side, side)
    button.setAutoRaise(True)
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    if split:
        button.setProperty("splitMenu", True)  # its own width and chevron in the style sheets
        button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
    if tooltip:
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
    if clicked is not None:
        button.clicked.connect(lambda _checked=False: clicked())
    return button


def text_button(parent: QWidget, icon: QIcon, text: str, tooltip: str, clicked: Callable[[], object]) -> QToolButton:
    """An icon and its words, for the few buttons of a bar that need them."""
    button = QToolButton(parent)
    button.setObjectName("barTextButton")
    button.setIcon(icon)
    button.setIconSize(QSize(16, 16))
    button.setText(text)
    button.setToolTip(tooltip)
    button.setAutoRaise(True)
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    button.setFixedHeight(BUTTON_SIDE)
    button.clicked.connect(lambda _checked=False: clicked())
    return button


def pill_button(parent: QWidget, text: str, tooltip: str, clicked: Callable[[], object],
                icon: QIcon | None = None) -> QPushButton:
    """A capsule that is one button: what is done from a panel's top, or to end what is being done."""
    button = QPushButton(text, parent)
    button.setObjectName("editPill")
    button.setToolTip(tooltip)
    button.setFixedHeight(CAPSULE_HEIGHT)
    button.setAutoDefault(False)
    if icon is not None:
        button.setIcon(icon)
        button.setIconSize(QSize(18, 18))
    button.clicked.connect(lambda _checked=False: clicked())
    return button


def menu_button(parent: QWidget, text: str = "", *, name: str = "chartViewMode") -> QToolButton:
    """Words that open a menu, with the small chevron of a pop-up; the caller gives it the menu."""
    button = QToolButton(parent)
    button.setObjectName(name)
    button.setText(text)
    button.setAutoRaise(True)
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    return button


class Capsule(QFrame):
    """The group: its widgets in a row, as tall as every other capsule."""

    def __init__(self, parent: QWidget | None = None, *, spacing: int = 1) -> None:
        super().__init__(parent)
        self.row = QHBoxLayout(self)
        self.row.setSpacing(spacing)
        self.setObjectName("chartNavPill")
        self.row.setContentsMargins(3, 2, 3, 2)
        self.setFixedHeight(CAPSULE_HEIGHT)

    def add(self, widget: QWidget) -> QWidget:
        self.row.addWidget(widget)
        return widget

    def add_button(self, icon: QIcon, tooltip: str, clicked: Callable[[], object] | None = None, *,
                   icon_size: int = 18) -> QToolButton:
        button = bar_button(self, icon, tooltip, clicked, icon_size=icon_size)
        self.row.addWidget(button)
        return button

    def buttons(self) -> list[QToolButton]:
        """Its buttons, in their order."""
        found = (self.row.itemAt(place).widget() for place in range(self.row.count()))
        return [widget for widget in found if isinstance(widget, QToolButton)]

    def add_line(self, *, gap: int = 3) -> None:
        """A thin line between two groups of buttons, *gap* on each side of it."""
        line = QFrame(self)
        line.setObjectName("chartNavSeparator")
        line.setFixedSize(1, 16)
        self.row.addSpacing(gap)
        self.row.addWidget(line, 0, Qt.AlignmentFlag.AlignVCenter)
        self.row.addSpacing(gap)
