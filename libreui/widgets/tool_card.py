"""A command as a card - a picture, its name, a line on what it does - and the small bar of a guide's steps."""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPalette, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

#: The side of a card's picture, in points.
CARD_PICTURE = 36


class ToolCard(QPushButton):
    """A button drawn as a card, its words wrapped to the width of the panel.

    It takes the focus and is clicked as any button; ``text()`` is the name, though the labels inside draw it. The
    properties "lead" (the page's main action) and "danger" (it takes something away) change its look.
    """

    def __init__(self, picture: QPixmap, title: str, hint: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._title = title
        self.setObjectName("toolCard")
        self.setAccessibleName(title)
        if hint:
            self.setAccessibleDescription(hint)
        # macOS lays a button out in a smaller rectangle (the room of the focus ring): cards in a column would overlap.
        self.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoDefault(False)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 8, 10, 8)
        row.setSpacing(10)
        self.picture = QLabel(self)
        self.picture.setPixmap(picture)
        self.picture.setFixedSize(CARD_PICTURE, CARD_PICTURE)
        row.addWidget(self.picture, 0, Qt.AlignmentFlag.AlignVCenter)
        words = QVBoxLayout()
        words.setSpacing(1)
        self.title_label = QLabel(title, self)
        self.title_label.setObjectName("toolCardTitle")
        self.title_label.setWordWrap(True)
        words.addWidget(self.title_label)
        self.hint_label: QLabel | None = None
        if hint:
            self.hint_label = QLabel(hint, self)
            self.hint_label.setWordWrap(True)
            self.hint_label.setProperty("muted", True)
            self.hint_label.setObjectName("toolCardHint")
            words.addWidget(self.hint_label)
        row.addLayout(words, 1)
        for label in self.findChildren(QLabel):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def text(self) -> str:
        return self._title

    def hasHeightForWidth(self) -> bool:  # noqa: N802 - Qt's name
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        layout = self.layout()
        return layout.heightForWidth(width) if layout is not None else super().heightForWidth(width)

    def sizeHint(self) -> QSize:  # noqa: N802
        layout = self.layout()
        return layout.sizeHint() if layout is not None else super().sizeHint()

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        layout = self.layout()
        return layout.minimumSize() if layout is not None else super().minimumSizeHint()


class StepBar(QWidget):
    """Where a guide is: a dash for each step, the ones done in the accent, this one in the colour it is given."""

    SEGMENT = 18
    GAP = 4
    HEIGHT = 4

    def __init__(self, count: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._count = count
        self._current = 0
        self._colour: QColor | None = None
        self.setFixedSize(count * self.SEGMENT + (count - 1) * self.GAP, self.HEIGHT + 2)

    def set_current(self, index: int, colour: str | None = None) -> None:
        """The step reached, from 0; without *colour* it is in the accent too."""
        self._current = index
        self._colour = QColor(colour) if colour else None
        self.setAccessibleName(f"{index + 1} / {self._count}")
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        accent = self.palette().color(QPalette.ColorRole.Highlight)
        rest = QColor(self.palette().color(QPalette.ColorRole.WindowText))
        rest.setAlphaF(0.15)
        for index in range(self._count):
            colour = accent if index < self._current else rest
            if index == self._current:
                colour = self._colour or accent
            painter.setBrush(colour)
            painter.drawRoundedRect(QRectF(index * (self.SEGMENT + self.GAP), 1, self.SEGMENT, self.HEIGHT), 2, 2)
        painter.end()
