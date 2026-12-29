"""A picture to look at closely - zoom, drag, a crop drawn with the mouse, marks on it - and its histogram."""
from __future__ import annotations

from collections.abc import Hashable, Iterable, Sequence
from typing import Any, NamedTuple

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QRubberBand,
    QWidget,
)


class ImageMark(NamedTuple):
    """A rectangle on the picture that can be clicked."""

    key: Hashable
    #: Left, top, width and height, as fractions of the picture shown.
    box: tuple[float, float, float, float]
    label: str = ""
    tooltip: str = ""


class ImageView(QGraphicsView):
    """The scene is always in pixels of the whole picture, whatever reduced copy of it is on view.

    The wheel and the pinch zoom, two fingers scroll, a double click goes from the whole picture to its real size.
    """

    zoomed = Signal()
    #: Left, top, right and bottom of the crop drawn, as fractions of the picture (see :meth:`set_cropping`).
    cropped = Signal(float, float, float, float)
    #: The key of the mark clicked.
    mark_clicked = Signal(object)

    MARK_COLOUR = QColor(48, 209, 88)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.item = QGraphicsPixmapItem()
        self.item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.scene().addItem(self.item)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setBackgroundBrush(QColor(28, 28, 30))
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.fitted = True
        self.cropping = False
        self._band = QRubberBand(QRubberBand.Shape.Rectangle, self.viewport())
        self._origin: QPoint | None = None
        self._marks: list[ImageMark] = []
        self._mark_items: list[QGraphicsItem] = []

    # The picture

    def set_image(self, image: QImage, full_width: float | None = None) -> None:
        """Show *image* as large as the whole picture it is a copy of, *full_width* pixels wide."""
        scale = (full_width or image.width()) / max(1, image.width())
        before = self.scene().sceneRect()
        self.item.setPixmap(QPixmap.fromImage(image))
        self.item.setScale(scale)
        rect = QRectF(0, 0, image.width() * scale, image.height() * scale)
        self.scene().setSceneRect(rect)
        self._draw_marks()
        # Other proportions (a crop, a rotation): fitted again. Small differences are only the rounding between
        # the reduced copy and the whole picture.
        if (self.fitted or abs(before.width() - rect.width()) > rect.width() * 0.01
                or abs(before.height() - rect.height()) > rect.height() * 0.01):
            self.fit()

    def clear(self) -> None:
        self.item.setPixmap(QPixmap())
        self.set_marks([])

    # The marks

    def set_marks(self, marks: Iterable[ImageMark]) -> None:
        self._marks = list(marks)
        self._draw_marks()

    def mark_at(self, position: QPoint) -> Any:
        """The key of the mark under a point of the view, the smallest where they overlap; None where there is none."""
        point = self.mapToScene(position)
        hits = [item for item in self._mark_items
                if isinstance(item, QGraphicsRectItem) and item.rect().contains(point)]
        if not hits:
            return None
        return min(hits, key=lambda item: item.rect().width() * item.rect().height()).data(0)

    def _draw_marks(self) -> None:
        for item in self._mark_items:
            self.scene().removeItem(item)
        self._mark_items = []
        whole = self.scene().sceneRect()
        if whole.isEmpty() or self.item.pixmap().isNull():
            return
        pen = QPen(self.MARK_COLOUR, 2)
        pen.setCosmetic(True)  # as thick at every zoom
        for mark in self._marks:
            x, y, w, h = mark.box
            if x + w <= 0 or y + h <= 0 or x >= 1 or y >= 1:
                continue  # cropped away
            box = QGraphicsRectItem(x * whole.width(), y * whole.height(), w * whole.width(), h * whole.height())
            box.setPen(pen)
            box.setData(0, mark.key)
            box.setToolTip(mark.tooltip)
            self.scene().addItem(box)
            self._mark_items.append(box)
            if mark.label:
                label = QGraphicsSimpleTextItem(mark.label)
                label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
                label.setBrush(QBrush(QColor("white")))
                label.setPen(QPen(QColor(0, 0, 0, 160), 0.6))
                font = label.font()
                font.setBold(True)
                font.setPointSize(13)
                label.setFont(font)
                label.setPos(x * whole.width(), (y + h) * whole.height())
                self.scene().addItem(label)
                self._mark_items.append(label)

    # The zoom

    def zoom_level(self) -> float:
        """Points of the screen for a pixel of the whole picture."""
        return self.transform().m11()

    def fit(self) -> None:
        self.fitted = True
        if not self.scene().sceneRect().isEmpty():
            self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        self.zoomed.emit()

    def actual(self) -> None:
        """A pixel of the picture for each pixel of the screen."""
        self.fitted = False
        scale = 1 / self.devicePixelRatioF()
        self.resetTransform()
        self.scale(scale, scale)
        self.zoomed.emit()

    def zoom(self, factor: float) -> None:
        if 0.02 <= self.zoom_level() * factor <= 8:
            self.fitted = False
            self.scale(factor, factor)
            self.zoomed.emit()

    def wheelEvent(self, event) -> None:  # noqa: N802 - Qt's name
        trackpad = not event.pixelDelta().isNull()
        if trackpad and not event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            super().wheelEvent(event)  # two fingers: it scrolls
            return
        if event.angleDelta().y():
            self.zoom(1.0015 ** event.angleDelta().y())
        event.accept()

    def viewportEvent(self, event: QEvent) -> bool:  # noqa: N802
        if (event.type() == QEvent.Type.NativeGesture
                and event.gestureType() == Qt.NativeGestureType.ZoomNativeGesture):
            self.zoom(1 + event.value())
            return True
        return super().viewportEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if not self.cropping:
            self.actual() if self.fitted else self.fit()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self.fitted:
            self.fit()

    # The crop

    def set_cropping(self, on: bool) -> None:
        """While on, dragging draws a rectangle, sent by *cropped*, instead of moving the picture."""
        self.cropping = on
        self.setDragMode(QGraphicsView.DragMode.NoDrag if on else QGraphicsView.DragMode.ScrollHandDrag)
        self.viewport().setCursor(Qt.CursorShape.CrossCursor if on else Qt.CursorShape.OpenHandCursor)
        self._band.hide()
        self._origin = None

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if self.cropping:
                self._origin = event.position().toPoint()
                self._band.setGeometry(self._origin.x(), self._origin.y(), 1, 1)
                self._band.show()
                return
            key = self.mark_at(event.position().toPoint())
            if key is not None:
                self.mark_clicked.emit(key)
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self.cropping and self._origin is not None:
            self._band.setGeometry(QRect(self._origin, event.position().toPoint()).normalized())
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self.cropping and self._origin is not None:
            area = self.mapToScene(self._band.geometry()).boundingRect()
            self._origin = None
            self._band.hide()
            whole = self.scene().sceneRect()
            area = area.intersected(whole)
            # A click alone crops nothing.
            if area.width() > whole.width() * 0.03 and area.height() > whole.height() * 0.03:
                self.cropped.emit(area.left() / whole.width(), area.top() / whole.height(),
                                  area.right() / whole.width(), area.bottom() / whole.height())
            return
        super().mouseReleaseEvent(event)


class Histogram(QWidget):
    """How many pixels there are at each level of red, green and blue."""

    COLOURS = (QColor(255, 69, 58, 100), QColor(48, 209, 88, 100), QColor(10, 132, 255, 100))

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.counts: list[list[float]] | None = None
        self._top = 1.0
        self.setFixedHeight(72)

    def set_counts(self, counts: Sequence[Sequence[float]] | None) -> None:
        """A sequence (or the row of an array) of counts for each channel, from the darkest level; None: empty."""
        self.counts = None if counts is None else [[float(count) for count in channel] for channel in counts]
        if self.counts:
            # Pure black and pure white, often a spike, must not flatten all the rest.
            between = sorted(count for channel in self.counts for count in channel[1:-1])
            self._top = max(1.0, between[round(0.99 * (len(between) - 1))]) if between else 1.0
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(127, 127, 127, 30))
        painter.drawRoundedRect(self.rect(), 8, 8)
        width, height = self.width() - 8, self.height() - 8
        for channel, colour in zip(self.counts or [], self.COLOURS):
            last = max(1, len(channel) - 1)
            points = [QPointF(4, height + 4)]
            points += [QPointF(4 + width * level / last, height + 4 - height * min(1.0, count / self._top))
                       for level, count in enumerate(channel)]
            points.append(QPointF(width + 4, height + 4))
            painter.setBrush(colour)
            painter.drawPolygon(QPolygonF(points))
        painter.end()
