"""The previous one, the next one: two arrows in a capsule, wherever a window steps through something."""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QSizePolicy, QToolButton, QWidget

from libreui.styles.icons import symbol_icon
from libreui.styles.style import action_presentation
from libreui.widgets.capsule import Capsule


def jump_arrow(parent: QWidget, action_id: str, callback: Callable[..., object], *, tooltip: str = "") -> QToolButton:
    """A back or forward arrow, with the icon and the words of *action_id* and no frame."""
    icon, text, default_tooltip = action_presentation(action_id)
    button = QToolButton(parent)
    button.setObjectName("chartJumpArrow")
    button.setIcon(icon)
    button.setIconSize(QSize(20, 20))
    button.setAutoRaise(True)
    button.setAccessibleName(text)
    button.setToolTip(tooltip or default_tooltip)
    button.setFixedSize(28, 28)
    button.clicked.connect(callback)
    return button


def arrow_pill(parent: QWidget, previous: QToolButton, following: QToolButton) -> QFrame:
    """The two arrows in one capsule, chevrons with a line between: the one look of every "previous, next"."""
    pill = Capsule(parent)
    for button, symbol, theme in ((previous, "chevron.left", "go-previous"), (following, "chevron.right", "go-next")):
        icon = symbol_icon(symbol, theme)
        if not icon.isNull():
            button.setIcon(icon)
        button.setIconSize(QSize(16, 16))
    pill.add(previous)
    pill.add_line(gap=0)
    pill.add(following)
    return pill


class Stepper(QWidget):
    """‹ › to the previous and the next of something; *actions* are the two arrows' names in the catalogue."""

    step = Signal(int)  # -1 the previous, +1 the next

    def __init__(self, parent: QWidget | None = None, *, actions: tuple[str, str] = ("back", "next"),
                 previous_tip: str = "", next_tip: str = "") -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        self._previous = jump_arrow(self, actions[0], lambda: self.step.emit(-1), tooltip=previous_tip)
        self._next = jump_arrow(self, actions[1], lambda: self.step.emit(1), tooltip=next_tip)
        row.addWidget(arrow_pill(self, self._previous, self._next))
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def set_position(self, index: int, count: int) -> None:
        """Enable only the arrows that have somewhere to go."""
        self._previous.setEnabled(index > 0)
        self._next.setEnabled(0 <= index < count - 1)
