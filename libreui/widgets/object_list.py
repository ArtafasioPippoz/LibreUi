"""A list of objects of several kinds, with + (a menu of the kinds) and - under it.

The upper half of "a list, and under it the properties of what is chosen": it knows names, icons and which rows are
chosen, nothing of what the objects are. The page that owns it keeps the objects and shows their properties.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QItemSelectionModel, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from libreui.styles.icons import symbol_icon
from libreui.styles.style import TidyMenu
from libreui.i18n import _
from libreui.widgets.capsule import Capsule, bar_button
from libreui.widgets.sf_widgets import LIST_ROW, mark_list

#: An object: its kind, and its place among those of its kind.
ObjectKey = tuple[str, int]


@dataclass(frozen=True)
class ObjectKind:
    """A kind of object: *add_text* is its entry in the + menu, "" for one that is not made here (nor deleted)."""

    key: str
    icon: QIcon
    add_text: str = ""
    tooltip: str = ""


class ObjectList(QWidget):
    """The list; what is chosen in it is told by selection_changed, never by the calls that set it."""

    selection_changed = Signal()
    add_requested = Signal(str)  # the kind
    delete_requested = Signal()

    def __init__(self, kinds: Sequence[ObjectKind], parent: QWidget | None = None, *, name: str = "",
                 rows: int = 5) -> None:
        super().__init__(parent)
        self._kinds = {kind.key: kind for kind in kinds}
        self._icons: dict[str, QIcon] = {}
        for kind in kinds:  # the same ink when chosen: Qt would tint it blue
            icon = self._icons[kind.key] = QIcon(kind.icon)
            for size in kind.icon.availableSizes():
                icon.addPixmap(kind.icon.pixmap(size), QIcon.Mode.Selected)
        self.view = QListWidget(self)
        self.view.setObjectName("objectList")
        self.view.setAccessibleName(name)
        self.view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.view.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setIconSize(QSize(16, 16))
        self.view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.view.setMinimumHeight(rows * LIST_ROW + 10)
        mark_list(self.view, rows=rows)
        self.view.itemSelectionChanged.connect(self._on_changed)

        self.add_button = self._button("plus", "list-add", "+", _("Add"))
        menu = TidyMenu(self.add_button)
        self.add_actions = {}
        for kind in kinds:
            if kind.add_text:
                action = menu.addAction(kind.icon, kind.add_text)
                action.setToolTip(kind.tooltip)
                action.triggered.connect(lambda _checked=False, key=kind.key: self.add_requested.emit(key))
                self.add_actions[kind.key] = action
        # Not the button's own menu: that would draw an arrow over the plus.
        self.add_button.clicked.connect(
            lambda: menu.exec(self.add_button.mapToGlobal(self.add_button.rect().bottomLeft())))
        self.delete_button = self._button("minus", "list-remove", "\u2212", _("Delete selected"))
        self.delete_button.clicked.connect(self.delete_requested)
        for key in (QKeySequence.StandardKey.Delete, Qt.Key.Key_Backspace):
            shortcut = QShortcut(QKeySequence(key), self.view)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(self.delete_button.click)  # nothing when the button is off

        buttons = Capsule(self, spacing=2)
        buttons.add(self.add_button)
        buttons.add(self.delete_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.view, 1)
        layout.addWidget(buttons, 0, Qt.AlignmentFlag.AlignLeft)
        self._update_buttons()

    def _button(self, symbol: str, theme: str, text: str, tooltip: str) -> QToolButton:
        icon = symbol_icon(symbol, theme)
        button = bar_button(self, icon, tooltip, icon_size=16)
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # the list is worked from the keyboard too
        if icon.isNull():
            button.setText(text)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        return button

    # -- What it holds

    def set_objects(self, objects: Sequence[tuple[ObjectKey, str, str]]) -> None:
        """Show *objects*: (key, name, tooltip) each. The same keys keep the rows, and what is chosen."""
        same = [key for key, _name, _tip in objects] == [self._key(row) for row in range(self.view.count())]
        self.view.blockSignals(True)
        try:
            if not same:
                self.view.clear()
                for key, _name, _tip in objects:
                    item = QListWidgetItem(self._icons[key[0]], "")
                    item.setData(Qt.ItemDataRole.UserRole, key)
                    self.view.addItem(item)
            for row, (_key, name, tooltip) in enumerate(objects):
                item = self.view.item(row)
                item.setText(" ".join(name.split()))  # one line each
                item.setToolTip(tooltip or name)
        finally:
            self.view.blockSignals(False)
        self._update_buttons()

    def _key(self, row: int) -> ObjectKey:
        kind, place = self.view.item(row).data(Qt.ItemDataRole.UserRole)
        return str(kind), int(place)

    def names(self) -> list[str]:
        return [self.view.item(row).text() for row in range(self.view.count())]

    # -- What is chosen

    def selected(self) -> list[ObjectKey]:
        return [self._key(row) for row in range(self.view.count()) if self.view.item(row).isSelected()]

    def current(self) -> ObjectKey | None:
        """The object whose properties are shown: the last one chosen, or the first of those chosen."""
        chosen = self.selected()
        row = self.view.currentRow()
        if row >= 0 and self._key(row) in chosen:
            return self._key(row)
        return chosen[0] if chosen else None

    def select(self, keys: Sequence[ObjectKey], current: ObjectKey | None = None) -> None:
        """Choose *keys*, without a selection_changed."""
        self.view.blockSignals(True)
        try:
            self.view.clearSelection()
            for row in range(self.view.count()):
                key = self._key(row)
                self.view.item(row).setSelected(key in keys)
                if key == (current if current is not None else next(iter(keys), None)):
                    self.view.setCurrentRow(row, QItemSelectionModel.SelectionFlag.NoUpdate)
                    self.view.scrollToItem(self.view.item(row))
        finally:
            self.view.blockSignals(False)
        self.view.viewport().update()
        self._update_buttons()

    def _on_changed(self) -> None:
        self._update_buttons()
        self.selection_changed.emit()

    def _update_buttons(self) -> None:
        self.delete_button.setEnabled(any(self._kinds[kind].add_text for kind, _place in self.selected()))
