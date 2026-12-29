"""A bar of small round buttons in one capsule that goes to more rows when the window is narrow.

    bar = PillBar()
    bar.button("open", "Open", self.open)
    bar.separator()                        # what follows may go to the next row, all together
    more = MoreMenu(bar, "More commands")
    more.button("info", "Information", self.show_info)
    bar.add(more.button_widget)
    layout.addWidget(PillBarArea(bar))     # keeps it in the middle, and arranges it to the width

A button's *key* is an action of the catalogue; a program that draws its own icons gives ``PillBar(icons=...)``, a
function from the key to the icon, asked again by :meth:`PillBar.refresh_icons` when the theme changes. Born in
PhotoLibre; ``widgets.capsule`` has the group that stays on one row.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QMenu, QSizePolicy, QToolButton, QVBoxLayout, QWidget

from libreui.i18n import _
from libreui.styles.icons import load_icon, symbol_icon
from libreui.styles.widgets import repolish_widget

BUTTON_SIDE = 28
MENU_EXTRA = 10  # room for the chevron of a button with a menu
ICON_SIDE = 18
BAR_HEIGHT = 42
ROW_HEIGHT = 36
MARGIN_LEFT, MARGIN_RIGHT = 10, 6
SEPARATOR = 13  # the line between two groups, with the air at its sides
EDGE = 2

Choices = Iterable[tuple[str, object]]


def _catalogue_icon(key: str) -> QIcon:
    icon = load_icon(key)
    if icon.isNull() and key == "more":
        icon = symbol_icon("ellipsis.circle", "view-more-symbolic")
    return icon


def _fill_choices(menu: QMenu, choices: Choices, pick: Callable[[Any], object]) -> None:
    """The (words, value) items of *menu*, one marked at a time; ``pick(value)`` when one is chosen."""
    group = QActionGroup(menu)
    group.setExclusive(True)
    for text, value in choices:
        action = menu.addAction(text)
        action.setCheckable(True)
        action.setData(value)
        group.addAction(action)
        action.triggered.connect(lambda _checked=False, v=value: pick(v))


class PillBar(QFrame):
    """Groups of controls with a line between them, on one row or more: a group is never broken."""

    def __init__(self, parent: QWidget | None = None, *, icons: Callable[[str], QIcon] | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pillBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)  # fit() decides the size
        self._icon_for = icons or _catalogue_icon
        self._column = QVBoxLayout(self)
        self._column.setContentsMargins(MARGIN_LEFT, 3, MARGIN_RIGHT, 3)
        self._column.setSpacing(0)
        self._groups: list[QWidget] = []
        self._lines: list[QFrame] = []
        self.rows: list[list[QWidget]] = []
        self._icons: dict[QToolButton | QAction, str] = {}
        self.separator()

    def add(self, widget: QWidget) -> QWidget:
        """Any widget, at the end of the last group."""
        self._groups[-1].layout().addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
        return widget

    def separator(self) -> None:
        """End the group: the controls that follow may go to the next row on their own."""
        group = QWidget(self)
        row = QHBoxLayout(group)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        group.setFixedHeight(ROW_HEIGHT)
        self._groups.append(group)

    def button(self, key: str, tooltip: str, clicked: Callable[[], object]) -> QToolButton:
        button = self.new_button(key, tooltip)
        button.clicked.connect(lambda _checked=False: clicked())
        self.add(button)
        return button

    def menu(self, key: str, tooltip: str, choices: Choices, pick: Callable[[Any], object]) -> QToolButton:
        """A button with a menu of (words, value); the item chosen stays marked (see :meth:`mark`)."""
        button = self.new_button(key, tooltip)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        button.setProperty("menu", True)  # its width and chevron in the style sheet
        button.setFixedSize(QSize(BUTTON_SIDE + MENU_EXTRA, BUTTON_SIDE))
        menu = QMenu(button)
        _fill_choices(menu, choices, pick)
        button.setMenu(menu)
        self.add(button)
        return button

    @staticmethod
    def mark(button: QToolButton | QAction, value: object) -> None:
        """Mark in the button's menu the item of *value*."""
        for action in button.menu().actions():
            action.setChecked(action.data() == value)

    def new_button(self, key: str, tooltip: str) -> QToolButton:
        """A button of the bar's look, not placed yet."""
        button = QToolButton(self)
        button.setObjectName("pillBarButton")
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        button.setAutoRaise(True)
        button.setIconSize(QSize(ICON_SIDE, ICON_SIDE))
        button.setFixedSize(QSize(BUTTON_SIDE, BUTTON_SIDE))
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_icon(button, key)
        return button

    def set_icon(self, target: QToolButton | QAction, key: str) -> None:
        """Give *target* the icon of *key*, now and at every :meth:`refresh_icons`."""
        self._icons[target] = key
        target.setIcon(self._icon_for(key))

    def refresh_icons(self) -> None:
        for target, key in self._icons.items():
            target.setIcon(self._icon_for(key))

    # The rows

    def _widths(self) -> list[int]:
        return [group.layout().sizeHint().width() for group in self._groups]

    def widest_group(self) -> int:
        """The narrowest the bar can be: its widest group, alone on a row."""
        return max(self._widths()) + MARGIN_LEFT + MARGIN_RIGHT + EDGE

    def one_row_width(self) -> int:
        widths = self._widths()
        return sum(widths) + SEPARATOR * (len(widths) - 1) + MARGIN_LEFT + MARGIN_RIGHT + EDGE

    def fit(self, width: int) -> None:
        """Arrange the groups in the rows that *width* has room for."""
        room = width - MARGIN_LEFT - MARGIN_RIGHT - EDGE
        rows: list[list[QWidget]] = []
        sizes: list[int] = []
        for group, size in zip(self._groups, self._widths()):
            if rows and sizes[-1] + SEPARATOR + size <= room:
                rows[-1].append(group)
                sizes[-1] += SEPARATOR + size
            else:
                rows.append([group])
                sizes.append(size)
        if rows != self.rows:
            self._arrange(rows)
        self.setFixedSize(max(sizes) + MARGIN_LEFT + MARGIN_RIGHT + EDGE, BAR_HEIGHT + ROW_HEIGHT * (len(rows) - 1))

    def _arrange(self, rows: list[list[QWidget]]) -> None:
        self.rows = rows
        while self._column.count():
            old = self._column.takeAt(0).layout()
            while old.count():
                old.takeAt(0)
            old.deleteLater()
        for line in self._lines:
            line.hide()
        used = 0
        for groups in rows:
            row = QHBoxLayout()
            row.setSpacing(0)
            row.addStretch(1)
            for place, group in enumerate(groups):
                if place:
                    if used == len(self._lines):
                        line = QFrame(self)
                        line.setObjectName("pillBarSeparator")
                        line.setFixedSize(1, 18)
                        self._lines.append(line)
                    row.addSpacing(SEPARATOR // 2)
                    row.addWidget(self._lines[used], 0, Qt.AlignmentFlag.AlignVCenter)
                    row.addSpacing(SEPARATOR // 2)
                    self._lines[used].show()
                    used += 1
                row.addWidget(group)
            row.addStretch(1)
            self._column.addLayout(row)


class MoreMenu:
    """The three dots: the commands used less, with their names.

    Filled with the bar's own methods (button, toggle, menu, separator), which here give a QAction; *button_widget*
    is placed with ``PillBar.add``.
    """

    def __init__(self, bar: PillBar, tooltip: str) -> None:
        self._bar = bar
        self.button_widget = bar.new_button("more", tooltip)
        self.button_widget.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._menu = QMenu(self.button_widget)
        self.button_widget.setMenu(self._menu)

    def button(self, key: str, text: str, clicked: Callable[[], object]) -> QAction:
        action = self._menu.addAction(text)
        self._bar.set_icon(action, key)
        action.triggered.connect(lambda _checked=False: clicked())
        return action

    def toggle(self, key: str, text: str, toggled: Callable[[bool], object]) -> QAction:
        action = self._menu.addAction(text)
        self._bar.set_icon(action, key)
        action.setCheckable(True)
        action.toggled.connect(toggled)
        return action

    def menu(self, key: str, text: str, choices: Choices, pick: Callable[[Any], object]) -> QAction:
        submenu = self._menu.addMenu(text)
        _fill_choices(submenu, choices, pick)
        self._bar.set_icon(submenu.menuAction(), key)
        return submenu.menuAction()

    def separator(self) -> None:
        self._menu.addSeparator()

    def set_active(self, on: bool) -> None:
        """Lit while something in the menu is on. A property, not setChecked: the click that opens the menu would
        change that too."""
        if self.is_active() != on:
            self.button_widget.setProperty("active", on)
            repolish_widget(self.button_widget)

    def is_active(self) -> bool:
        return bool(self.button_widget.property("active"))


class PillBarArea(QWidget):
    """The strip a PillBar stands in: it keeps the bar in the middle and arranges it to its own width."""

    def __init__(self, bar: PillBar, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.bar = bar
        bar.setParent(self)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._fit()

    def _fit(self) -> None:
        self.bar.fit(self.width() if self.testAttribute(Qt.WidgetAttribute.WA_Resized) else self.bar.one_row_width())
        if self.height() != self.bar.height():
            self.setFixedHeight(self.bar.height())
        self.bar.move(max(0, (self.width() - self.bar.width()) // 2), 0)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        return QSize(self.bar.one_row_width(), self.bar.height())

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(self.bar.widest_group(), self.bar.height())

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._fit()

    def event(self, event: QEvent) -> bool:
        done = super().event(event)
        # Another style or font: the groups have other sizes.
        if event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Show):
            self._fit()
        elif event.type() == QEvent.Type.StyleChange:
            QTimer.singleShot(0, self, self._fit)  # once the buttons have it too
        return done


class SortButton(QObject):
    """What a list is sorted by: a button of the bar whose arrow is the direction, its menu the columns and the two
    directions. *choices* is (column, words); *icons* the keys of the arrow up and the arrow down."""

    changed = Signal(int, object)  # column, Qt.SortOrder

    def __init__(self, choices: Iterable[tuple[int, str]], bar: PillBar, *,
                 icons: tuple[str, str] = ("up", "down")) -> None:
        super().__init__(bar)
        self._bar = bar
        self._arrows = icons
        self.column: int | None = None
        self.order = Qt.SortOrder.AscendingOrder
        self.button = bar.menu(icons[0], "", [(name, column) for column, name in choices], self._pick)
        menu = self.button.menu()
        self.columns = list(menu.actions())
        menu.addSeparator()
        directions = QActionGroup(menu)
        self.directions: dict[Qt.SortOrder, QAction] = {}
        for order, text in ((Qt.SortOrder.AscendingOrder, _("Ascending")),
                            (Qt.SortOrder.DescendingOrder, _("Descending"))):
            action = menu.addAction(text)
            action.setCheckable(True)
            directions.addAction(action)
            action.triggered.connect(lambda _checked=False, o=order: self._turn(o))
            self.directions[order] = action
        self._show()

    def follow(self, column: int, order: Qt.SortOrder) -> None:
        """The order was changed elsewhere (a click on a header): show it, without sending it."""
        self.column = column if any(action.data() == column for action in self.columns) else None
        self.order = order
        self._show()

    def _pick(self, column: int) -> None:
        self.column = column
        self._show()
        self.changed.emit(column, self.order)

    def _turn(self, order: Qt.SortOrder) -> None:
        self.order = order
        self._show()
        if self.column is not None:
            self.changed.emit(self.column, order)

    def _show(self) -> None:
        self._bar.set_icon(self.button, self._arrows[0 if self.order == Qt.SortOrder.AscendingOrder else 1])
        name = _("Other column")
        for action in self.columns:
            action.setChecked(action.data() == self.column)
            if action.isChecked():
                name = action.text()
        direction = self.directions[self.order]
        direction.setChecked(True)
        tooltip = f"{_('Sort by')}: {name} ({direction.text().lower()})"
        self.button.setToolTip(tooltip)
        self.button.setAccessibleName(tooltip)
