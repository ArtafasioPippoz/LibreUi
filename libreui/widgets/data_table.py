"""A table to read and choose from, not to write in; and the small + and - that opens a group of rows."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QHeaderView, QTableWidget, QWidget


def data_table(headers: Sequence[str], stretch: int = 0, rows: int = 0, single: bool = True,
               parent: QWidget | None = None) -> QTableWidget:
    """Whole rows chosen, one or (*single* False) more; the column *stretch* takes the room the others leave."""
    table = QTableWidget(rows, len(headers), parent)
    table.setObjectName("dataTable")
    table.setAlternatingRowColors(True)
    table.setHorizontalHeaderLabels(list(headers))
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection if single
                           else QTableWidget.SelectionMode.ExtendedSelection)
    header = table.horizontalHeader()
    for column in range(len(headers)):
        header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch if column == stretch
                                    else QHeaderView.ResizeMode.ResizeToContents)
    return table


def square_toggle_icon(*, opened: bool, color: QColor) -> QIcon:
    """A small square with a minus (*opened*) or a plus in it."""
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color)
        pen.setWidthF(3.5)
        painter.setPen(pen)
        painter.drawRoundedRect(QRectF(3, 3, 42, 42), 6, 6)
        pen.setWidthF(4.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(14, 24), QPointF(34, 24))
        if not opened:
            painter.drawLine(QPointF(24, 14), QPointF(24, 34))
    finally:
        painter.end()
    return QIcon(pixmap)
