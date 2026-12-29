"""A text box as tall as what is written in it, between a least and a most number of lines."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QPlainTextEdit, QWidget


class GrowingText(QPlainTextEdit):
    """*least* lines at first, taller as the text grows up to *most*; then it scrolls.

    *room* is what the style puts around the text, above and below together, in pixels.
    """

    def __init__(self, parent: QWidget | None = None, *, least: int = 3, most: int = 12, room: int = 12) -> None:
        super().__init__(parent)
        self._least, self._most, self._room = least, most, room
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.textChanged.connect(self._fit)
        self._fit()

    def _fit(self) -> None:
        # A plain text document measures its height in lines, the wrapped ones counted.
        lines = min(max(round(self.document().size().height()), self._least), self._most)
        height = lines * self.fontMetrics().lineSpacing() + 2 * round(self.document().documentMargin()) + self._room
        if height != self.height():
            self.setFixedHeight(height)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._fit()  # the lines wrap elsewhere

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt override
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._fit()
