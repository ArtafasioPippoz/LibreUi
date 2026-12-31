"""The application's own controls drawn as Apple's SF Symbols app draws its own: the sidebar's rows, Chart properties'
menus and switches, the choice in a list and in a table.

Each class paints itself from the application's palette, so it follows light and dark, and is the Qt control it
stands for with another face.
"""
from __future__ import annotations

import weakref

from PySide6.QtCore import QEvent, QModelIndex, QObject, QPersistentModelIndex, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QIcon, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QListView,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QToolButton,
    QWidget,
)

from libreui.styles.icons import colored_icon, mac_look

# The one scale: every radius and height of these widgets is one of these.
RADIUS_CONTROL = 6
RADIUS_ROW = 8
ROW_HEIGHT = 32
#: A round button and every capsule of the window's bars: SF Symbols' own size. Their buttons are 28, 4 inside.
CAPSULE_HEIGHT = 36
#: The window's own bars; its lights, the capsules and the search have their centre half way down.
TOOLBAR_HEIGHT = 52


# ----------------------------------------------------------------------
# Colours and drawing
# ----------------------------------------------------------------------
def _is_dark(_widget: QWidget) -> bool:
    # The application's palette: a sheet with a transparent background makes the widget's own read as black.
    return QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128


def _ink(widget: QWidget, alpha: float) -> QColor:
    """Black over a light theme, white over a dark one, at *alpha* (0-1)."""
    level = 255 if _is_dark(widget) else 0
    return QColor(level, level, level, round(alpha * 255))


def _text(widget: QWidget, secondary: bool = False) -> QColor:
    colour = QColor(widget.palette().color(QPalette.ColorRole.WindowText))
    if secondary or not widget.isEnabled():
        colour.setAlphaF(0.55 if widget.isEnabled() else 0.35)
    return colour


def _accent(widget: QWidget) -> QColor:
    return widget.palette().color(QPalette.ColorRole.Highlight)


def _font(widget: QWidget, points: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont(widget.font())
    font.setPointSize(points)
    font.setWeight(weight)
    return font


def _painter(widget: QWidget) -> QPainter:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    return painter


def _round(painter: QPainter, rect: QRectF, radius: float, fill: QColor, edge: QColor | None = None) -> None:
    painter.setBrush(fill)
    painter.setPen(QPen(edge, 1) if edge is not None else Qt.PenStyle.NoPen)
    painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5) if edge is not None else rect, radius, radius)
    painter.setPen(Qt.PenStyle.NoPen)


def _focus_ring(widget: QWidget, painter: QPainter, rect: QRectF, radius: float) -> None:
    """The keyboard's place, drawn only while the widget has the focus."""
    if widget.hasFocus():
        ring = _accent(widget)
        ring.setAlphaF(0.55)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(ring, 2))
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), radius, radius)
        painter.setPen(Qt.PenStyle.NoPen)


def _draw_icon(painter: QPainter, icon: QIcon, centre: QPointF, size: int, tint: QColor | None) -> None:
    """*icon* centred, in *tint* or, with None, in its own colours."""
    if icon.isNull():
        return
    shown = icon if tint is None else colored_icon(icon, QColor(tint.rgb()), size)
    painter.save()
    if tint is not None:
        painter.setOpacity(tint.alphaF())
    shown.paint(painter, QRect(round(centre.x() - size / 2), round(centre.y() - size / 2), size, size))
    painter.restore()


def _draw_chevrons(painter: QPainter, centre: QPointF, colour: QColor) -> None:
    """The up-and-down pair of a pop-up button."""
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(colour, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    for direction in (-1, 1):
        path = QPainterPath(QPointF(centre.x() - 3, centre.y() + direction * 2))
        path.lineTo(centre.x(), centre.y() + direction * 5)
        path.lineTo(centre.x() + 3, centre.y() + direction * 2)
        painter.drawPath(path)
    painter.setPen(Qt.PenStyle.NoPen)


# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------
class SFSidebarRow(QToolButton):
    """An icon and a name; a grey rounded ground and heavier words when chosen.

    The icon is in the accent while the window is the active one and grey while it is not, as every Mac sidebar.
    With no text (a rail collapsed to icons) the icon is centred.
    """

    def __init__(self, text: str, icon: QIcon, parent: QWidget | None = None, *, tinted: bool = True) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setText(text)
        self.setIcon(icon)
        self.setAccessibleName(text)
        self.setCheckable(True)
        self.setFixedHeight(ROW_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._tinted = tinted

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        words = QFontMetrics(_font(self, 13, QFont.Weight.DemiBold)).horizontalAdvance(self.text())
        return QSize(40 + words + 10 if self.text() else 40, ROW_HEIGHT)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(40, ROW_HEIGHT)

    def event(self, event: QEvent) -> bool:
        if event.type() in (QEvent.Type.WindowActivate, QEvent.Type.WindowDeactivate):
            self.update()
        return super().event(event)

    def _tint(self) -> QColor | None:
        if not self._tinted:
            return None
        return _accent(self) if self.isActiveWindow() and self.isEnabled() else _text(self, secondary=True)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = _painter(self)
        rect = QRectF(self.rect())
        chosen = self.isChecked()
        if chosen or self.isDown() or self.underMouse():
            _round(painter, rect, RADIUS_ROW, _ink(self, 0.085 if chosen or self.isDown() else 0.04))
        across = 22 if self.text() else rect.center().x()
        _draw_icon(painter, self.icon(), QPointF(across, rect.center().y()), 18, self._tint())
        painter.setFont(_font(self, 13, QFont.Weight.DemiBold if chosen else QFont.Weight.Normal))
        painter.setPen(_text(self))
        space = self.rect().adjusted(40, 0, -8, 0)
        painter.drawText(space, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         painter.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, space.width()))
        _focus_ring(self, painter, rect, RADIUS_ROW)


class SFLinkRow(QToolButton):
    """A row of a card that opens something: an icon, its name, a value at the right and a chevron."""

    HEIGHT = 40

    def __init__(self, text: str, icon: QIcon, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setText(text)
        self.setIcon(icon)
        self.setAccessibleName(text)
        self.setFixedHeight(self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.value = ""

    def set_value(self, value: str) -> None:
        self.value = value
        self.setAccessibleName(f"{self.text()} {value}".strip())
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        metrics = QFontMetrics(_font(self, 13))
        return QSize(76 + metrics.horizontalAdvance(self.text() + self.value), self.HEIGHT)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(120, self.HEIGHT)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = _painter(self)
        rect = QRectF(self.rect())
        if self.isDown() or self.underMouse():
            _round(painter, rect.adjusted(3, 3, -3, -3), RADIUS_ROW, _ink(self, 0.085 if self.isDown() else 0.04))
        middle = rect.center().y()
        _draw_icon(painter, self.icon(), QPointF(22, middle), 18, _accent(self))
        painter.setFont(_font(self, 13))
        painter.setPen(_text(self, secondary=True))
        space = self.rect().adjusted(40, 0, -28, 0)
        painter.drawText(space, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self.value)
        left = space.width() - painter.fontMetrics().horizontalAdvance(self.value) - 8
        painter.setPen(_text(self))
        painter.drawText(space, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         painter.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, left))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(_text(self, secondary=True), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        across = rect.right() - 14
        painter.drawPolyline([QPointF(across - 2, middle - 4), QPointF(across + 2, middle), QPointF(across - 2, middle + 4)])
        _focus_ring(self, painter, rect.adjusted(3, 3, -3, -3), RADIUS_ROW)


class SFShareBar(QWidget):
    """A thin bar, the *share* of it at its right in orange and the rest in the accent."""

    ORANGE = QColor("#F0A030")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.share = 0.0
        self.setFixedHeight(6)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_share(self, share: float) -> None:
        self.share = min(max(share, 0.0), 1.0)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = _painter(self)
        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, 3, 3)
        painter.setClipPath(path)
        painter.fillRect(rect, _accent(self))
        if self.share:  # never so little that it is not seen
            width = max(rect.width() * self.share, 4.0)
            painter.fillRect(QRectF(rect.right() - width, rect.top(), width, rect.height()), self.ORANGE)


# ----------------------------------------------------------------------
# Controls
# ----------------------------------------------------------------------
def _paint_switch(box: QCheckBox, painter: QPainter, track: QRectF) -> None:
    painter.setOpacity(1.0 if box.isEnabled() else 0.45)
    _round(painter, track, 9, _accent(box) if box.isChecked() else _ink(box, 0.18))
    knob = QRectF(track.right() - 22 if box.isChecked() else track.left() + 1.5, track.top() + 1.5, 20.5, 15)
    _round(painter, knob, 7.5, QColor("white"))
    _focus_ring(box, painter, track, 9)
    painter.setOpacity(1.0)


class _PopupRow(QStyledItemDelegate):
    """An entry of a combo box's list as a Mac menu's: a tick at the chosen one, a rounded blue ground when lit.

    In the other styles as the sheet has it; asked each time, so a list follows a change of style."""

    def __init__(self, combo: QComboBox) -> None:
        super().__init__(combo)
        self._combo = weakref.ref(combo)

    @staticmethod
    def _is_separator(index: QModelIndex | QPersistentModelIndex) -> bool:
        return index.data(Qt.ItemDataRole.AccessibleDescriptionRole) == "separator"

    def sizeHint(self, option: QStyleOptionViewItem,  # noqa: N802 - Qt override
                 index: QModelIndex | QPersistentModelIndex) -> QSize:
        if self._is_separator(index):
            return QSize(20, 11)
        if not mac_look():
            return super().sizeHint(option, index)
        self.initStyleOption(option, index)
        icon = 0 if option.icon.isNull() else option.decorationSize.width() + 8
        size = QSize(26 + icon + option.fontMetrics.horizontalAdvance(option.text) + 18,
                     max(26, option.decorationSize.height() + 6 if icon else 0))
        asked = index.data(Qt.ItemDataRole.SizeHintRole)
        return size.expandedTo(asked) if isinstance(asked, QSize) else size

    def paint(self, painter: QPainter, option: QStyleOptionViewItem,
              index: QModelIndex | QPersistentModelIndex) -> None:
        combo = self._combo()
        if combo is None:
            return
        if not mac_look() and not self._is_separator(index):
            super().paint(painter, option, index)
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(option.rect)
        if self._is_separator(index):
            painter.fillRect(QRectF(rect.left() + 10, rect.center().y(), rect.width() - 20, 1), _ink(combo, 0.10))
            painter.restore()
            return
        self.initStyleOption(option, index)
        enabled = bool(option.state & QStyle.StateFlag.State_Enabled)
        lit = enabled and bool(option.state & QStyle.StateFlag.State_Selected)
        ground = index.data(Qt.ItemDataRole.BackgroundRole)
        if lit:
            _round(painter, rect, 5, combo.palette().color(QPalette.ColorRole.Highlight))
        elif isinstance(ground, QBrush):
            painter.fillRect(rect, ground)
        own = index.data(Qt.ItemDataRole.ForegroundRole)
        ink = (combo.palette().color(QPalette.ColorRole.HighlightedText) if lit
               else own.color() if isinstance(own, QBrush) else own if isinstance(own, QColor)
               else _text(combo) if enabled else _ink(combo, 0.45))
        if index.row() == combo.currentIndex() and index.parent() == combo.rootModelIndex():
            pen = QPen(ink, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            x, y = rect.left() + 9, rect.center().y()
            painter.drawPolyline([QPointF(x, y + 0.5), QPointF(x + 3, y + 4), QPointF(x + 8.5, y - 4)])
        left = option.rect.left() + 26
        if not option.icon.isNull():
            side = option.decorationSize
            option.icon.paint(painter, QRect(QPoint(left, round(rect.center().y() - side.height() / 2)), side))
            left += side.width() + 8
        painter.setPen(ink)
        painter.setFont(option.font)
        space = QRect(left, option.rect.top(), option.rect.right() - left - 8, option.rect.height())
        painter.drawText(space, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         option.fontMetrics.elidedText(option.text, Qt.TextElideMode.ElideRight, space.width()))
        painter.restore()


class _PopupGround(QObject):
    """The card under the list a combo box opens. Qt paints its container's sheet only for a combo box that is not
    editable, and only in some styles: not in Windows' own, where the list lay see-through on the window under it.

    And the rows of any list placed again as it opens: Qt placed them before the sheet gave them their height, and
    in the Windows 11 style they lay over each other."""

    def __init__(self, combo: QComboBox, container: QWidget) -> None:
        super().__init__(container)
        self._combo = weakref.ref(combo)
        container.installEventFilter(self)

    def eventFilter(self, container: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        if event.type() not in (QEvent.Type.Show, QEvent.Type.Paint) or not isinstance(container, QWidget):
            return False
        combo = self._combo()
        if combo is not None:
            if event.type() == QEvent.Type.Show:
                combo.view().scheduleDelayedItemsLayout()
            else:  # before Qt's own painting, which where it comes draws the same card over this one
                palette = QApplication.palette()
                painter = QPainter(container)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(palette.color(QPalette.ColorRole.Mid))
                painter.setBrush(palette.color(QPalette.ColorRole.Base))
                painter.drawRoundedRect(QRectF(container.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 9.5, 9.5)
                painter.end()
        return False


def frame_combo_popup(container: QWidget) -> None:
    """The one frame of the list a combo box opens: a rounded card on a see-through window."""
    container.setWindowFlag(Qt.WindowType.FramelessWindowHint)
    container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    container.setStyleSheet(
        "QComboBoxPrivateContainer { background: palette(base); border: 1px solid palette(mid);"
        " border-radius: 10px; padding: 5px; }"
        "QAbstractItemView { background: transparent; border: none; padding: 0; outline: 0;"
        " selection-background-color: transparent; }")


def style_combo_popup(combo: QComboBox, container: QWidget) -> None:
    """The list a combo box opens: its card, and its rows as the style in use has them."""
    frame_combo_popup(container)
    _PopupGround(combo, container)
    combo.setItemDelegate(_PopupRow(combo))


# ----------------------------------------------------------------------
# Chart properties: the same faces on the application's own controls
# ----------------------------------------------------------------------
def in_panel(widget: QWidget) -> bool:
    """Whether *widget* is on a page of Chart properties under the Mac's own style, and not in a table there."""
    if not mac_look():
        return False
    parent = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, QAbstractItemView):
            return False
        if parent.property("inspectorPage"):
            return True
        parent = parent.parentWidget()
    return False


class PanelCombo(QComboBox):
    """A combo box that shows as :class:`SFPopup` in Chart properties and as itself elsewhere.

    With the property "leading" its words are at the left: a chooser alone on its row, with no name beside it.
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # The whole of it is laid out: Cocoa's inset for its own drawing would cut what is drawn here.
        self.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect, mac_look())

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self.isEditable() or not in_panel(self):
            super().paintEvent(event)
            return
        painter = _painter(self)
        rect = QRectF(self.rect())
        badge = QRectF(rect.right() - 20, rect.center().y() - 10, 20, 20)
        icon, size = self.itemIcon(self.currentIndex()), self.iconSize()
        lead = 0 if icon.isNull() else size.width() + 8
        painter.setFont(self.font())
        room = round(badge.left()) - 8 - lead
        words = painter.fontMetrics().elidedText(self.currentText() or self.placeholderText(),
                                                 Qt.TextElideMode.ElideRight, max(room, 0))
        left = badge.left() - 8 - painter.fontMetrics().horizontalAdvance(words)
        if self.property("leading"):
            left = lead + 6
        if self.underMouse() and self.isEnabled():
            _round(painter, QRectF(left - lead - 6, badge.top() - 2, rect.right() - left + lead + 6, 24),
                   RADIUS_CONTROL, _ink(self, 0.05))
        _round(painter, badge, 10, _ink(self, 0.09))
        _draw_chevrons(painter, badge.center(), _text(self))
        painter.setPen(_text(self))
        painter.drawText(QRectF(left, 0, badge.left() - left, rect.height()), Qt.AlignmentFlag.AlignVCenter, words)
        if lead:
            painter.setOpacity(1.0 if self.isEnabled() else 0.4)
            icon.paint(painter, QRect(round(left) - lead, round(rect.center().y() - size.height() / 2),
                                      size.width(), size.height()))
            painter.setOpacity(1.0)
        _focus_ring(self, painter, rect, RADIUS_CONTROL)


class PanelCheck(QCheckBox):
    """A check box that shows as a switch at the right of its row in Chart properties, and as itself elsewhere.

    Its words are at the left of the row; with the property "beside", against the switch - a row with a name of
    its own.
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # The whole of it is laid out: Cocoa's inset for its own drawing would cut what is drawn here.
        self.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect, True)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        if not in_panel(self):
            return super().sizeHint()
        words = self.fontMetrics().horizontalAdvance(self.text()) + 14 if self.text() else 0
        return QSize(words + 36, 28)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(60 if self.text() else 36, 28) if in_panel(self) else super().minimumSizeHint()

    def _places(self) -> tuple[QRectF, QRectF]:
        """The words' and the switch's."""
        track = QRectF(self.width() - 36, (self.height() - 18) / 2, 36, 18)
        width = min(self.fontMetrics().horizontalAdvance(self.text()) + 1.0, max(track.left() - 10, 0.0))
        return QRectF(track.left() - 10 - width if self.property("beside") else 0, 0, width, self.height()), track

    def hitButton(self, position) -> bool:  # noqa: N802 - Qt override
        if not in_panel(self):
            return super().hitButton(position)
        return any(place.contains(QPointF(position)) for place in self._places())

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        if not in_panel(self):
            super().paintEvent(event)
            return
        words, track = self._places()
        painter = _painter(self)
        painter.setPen(_text(self))
        painter.drawText(words, Qt.AlignmentFlag.AlignVCenter, self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, round(words.width())))
        painter.setPen(Qt.PenStyle.NoPen)
        _paint_switch(self, painter, track)


class RuledRows(QWidget):
    """Rows of a grid or a form with a hairline between them in Chart properties; nothing drawn elsewhere."""

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        layout = self.layout()
        if not isinstance(layout, (QGridLayout, QFormLayout)) or not in_panel(self):
            return
        spans: dict[int, tuple[int, int]] = {}
        for index in range(layout.count()):
            item = layout.itemAt(index)
            if item is None or item.isEmpty():
                continue
            row, place = layout.getItemPosition(index)[0], item.geometry()
            top, bottom = spans.get(row, (place.top(), place.bottom()))
            spans[row] = min(top, place.top()), max(bottom, place.bottom())
        painter = _painter(self)
        ends = [spans[row] for row in sorted(spans)]
        for (_top, bottom), (top, _bottom) in zip(ends, ends[1:]):
            painter.fillRect(0, (bottom + top) // 2, self.width(), 1, _ink(self, 0.08))


def panel_label(text: str) -> str:
    """A row's name: bare under the Mac's own style, as the platform writes it elsewhere."""
    from libreui.styles.widgets import field_label

    return text.rstrip(":") if mac_look() else field_label(text)


def place_control(layout: QGridLayout | QFormLayout, control: QWidget) -> None:
    """A number's field short and at the right of its row, as SF Symbols'; the other controls fill the row."""
    if mac_look() and isinstance(control, QAbstractSpinBox):
        control.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect, True)
        control.setMinimumWidth(84)
        control.setMaximumWidth(124)
        control.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.setAlignment(control, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)


# ----------------------------------------------------------------------
# Table
# ----------------------------------------------------------------------
class RowBand(QStyledItemDelegate):
    """A cell on the rounded grey ground of what is chosen, under the Mac's own style; elsewhere a plain delegate.

    The ground is one for cells chosen side by side - a row, a block, a column -, rounded where the choice ends.
    Every other row of a view with alternating rows has a lighter one, whole and rounded, as SF Symbols' list.
    """

    def paint(self, painter: QPainter, option: QStyleOptionViewItem,
              index: QModelIndex | QPersistentModelIndex) -> None:
        view = option.widget  # type: ignore[attr-defined]
        banded = mac_look() and isinstance(view, QTableView) and view.selectionModel().isSelected(index)
        coloured = banded and index.data(Qt.ItemDataRole.BackgroundRole) is not None
        if banded and not coloured:
            self._band(painter, option.rect, index, view)
        elif (mac_look() and isinstance(view, QTableView) and view.property("bandedRows") and index.row() % 2
              and view.alternatingRowColors() and index.data(Qt.ItemDataRole.BackgroundRole) is None):
            self._band(painter, option.rect, index, view, stripe=True)
        super().paint(painter, option, index)
        if coloured:  # a cell with a ground of its own would hide the band
            self._band(painter, option.rect, index, view)

    @staticmethod
    def _band(painter: QPainter, cell: QRect, index: QModelIndex | QPersistentModelIndex, view: QTableView,
              *, stripe: bool = False) -> None:
        chosen, header, model = view.selectionModel().isSelected, view.horizontalHeader(), index.model()

        def neighbour(step: int) -> int | None:
            """The column shown on that side; None at the table's edge."""
            place = header.visualIndex(index.column()) + step
            while 0 <= place < header.count():
                column = header.logicalIndex(place)
                if not header.isSectionHidden(column):
                    return column
                place += step
            return None

        left, right = neighbour(-1), neighbour(1)

        def beside(column: int | None) -> bool:
            return column is not None and (stripe or chosen(model.index(index.row(), column)))

        def over(step: int) -> bool:
            row = index.row() + step
            return not stripe and 0 <= row < model.rowCount() and not view.isRowHidden(row) and chosen(
                model.index(row, index.column()))

        # Past the cell where the choice goes on (cut by the clip), and a little inside it where it ends.
        rect = QRectF(cell).adjusted(-20 if beside(left) else (4 if left is None else 1), -20 if over(-1) else 1,
                                     20 if beside(right) else (-4 if right is None else -1),
                                     20 if over(1) else -1)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipRect(cell, Qt.ClipOperation.IntersectClip)
        _round(painter, rect, RADIUS_CONTROL, _ink(view, 0.045 if stripe else 0.13))
        painter.restore()


def mark_banded(view: QTableView) -> None:
    """Give *view* the rounded grey choice and the light header (the bandedRows rules of themes._MAC_PANEL)."""
    from libreui.styles.themes import apply_fusion_for_item_view_styling

    view.setProperty("bandedRows", True)
    if mac_look():
        apply_fusion_for_item_view_styling(view)
        view.setShowGrid(False)
        view.horizontalHeader().setHighlightSections(False)
        view.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    view.setItemDelegate(RowBand(view))


#: A row of a list marked with mark_list: its height, the gap to the next included.
LIST_ROW = 30


def mark_list(view: QListView, *, rows: int | None = None, fusion: bool = True) -> None:
    """Give *view*, a list of data, the Mac's rows: taller, larger text, a rounded grey choice.

    The bandedList rules of themes._MAC_PANEL; nothing under another style. *rows*: the list's height is that many
    of them - its fixed height if it had one, else its least. *fusion* False: the caller gave it that style already.
    """
    if not mac_look():
        return
    from libreui.styles.themes import apply_fusion_for_item_view_styling

    view.setProperty("bandedList", True)
    if fusion:
        apply_fusion_for_item_view_styling(view)
    if rows is not None:
        height = rows * LIST_ROW + 10
        if view.minimumHeight() == view.maximumHeight():
            view.setFixedHeight(height)
        else:
            view.setMinimumHeight(height)
