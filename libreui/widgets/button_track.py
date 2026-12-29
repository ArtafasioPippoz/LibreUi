"""Buttons side by side in one grey track, the chosen one raised.

``inspector.SegmentedControl`` makes its own segments, words or icons, and always has one chosen. This one holds the
buttons it is given - with a text, an icon, a shortcut - and can leave them all off.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractButton, QButtonGroup, QFrame, QHBoxLayout, QPushButton, QSizePolicy, QWidget


class ButtonTrack(QFrame):
    """*exclusive*: one is on at a time; otherwise each is on or off by itself."""

    def __init__(self, exclusive: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("buttonTrack")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(3, 3, 3, 3)
        self.row.setSpacing(2)
        self.group = QButtonGroup(self) if exclusive else None

    def add(self, button: QAbstractButton, stretch: int = 0) -> QAbstractButton:
        button.setCheckable(True)
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if isinstance(button, QPushButton):
            button.setAutoDefault(False)
        if self.group is not None:
            self.group.addButton(button)
        self.row.addWidget(button, stretch)
        return button
