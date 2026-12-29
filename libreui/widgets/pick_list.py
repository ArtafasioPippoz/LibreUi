"""A drop-down list that is a menu: its title shows while it is closed, and a choice runs or is sent as text."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import QComboBox, QWidget

from libreui.i18n import _
from libreui.logger import applogger
from libreui.styles.style import CONTEXT_MENU_ICONS, load_icon


class PickList(QComboBox):
    """A standard drop-down list that is a menu: its title shows while closed, a choice runs and the title
    comes back. *fill(list)* adds the items each time the list opens; an item's data is the text to write
    (sent as ``picked``) or a callable, run."""

    #: The text of the item chosen.
    picked = Signal(str)

    def __init__(self, parent: QWidget | None, title: str, tooltip: str,
                 fill: Callable[[PickList], None] | None = None) -> None:
        super().__init__(parent)
        self._fill, self._title = fill, title
        self.setToolTip(tooltip)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(max(6, len(title)))
        self.setMaxVisibleItems(20)
        self.activated.connect(self._chosen)
        self._reset()

    def _reset(self) -> None:
        """Empty but for the title: item 0, shown while closed in the text's own colour (a placeholder is
        grey, as if disabled), hidden in the open list."""
        self.clear()
        self.addItem(self._title)
        self.view().setRowHidden(0, True)
        self.setCurrentIndex(0)

    # -- Items -----------------------------------------------------------------

    def add(self, label: str, data: Any, tooltip: str = "", icon: str = "") -> None:
        if icon and CONTEXT_MENU_ICONS:
            self.addItem(load_icon(icon), label, data)
        else:
            self.addItem(label, data)
        if tooltip:
            self.setItemData(self.count() - 1, tooltip, Qt.ItemDataRole.ToolTipRole)
        self.setCurrentIndex(0)

    def add_header(self, label: str) -> None:
        """A title in the list, not chosen: the table its columns follow, say."""
        self.addItem(label)
        item = self._item(self.count() - 1)
        if item is not None:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable & ~Qt.ItemFlag.ItemIsEnabled)
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        self.setCurrentIndex(0)

    def add_separator(self) -> None:
        if self.count() > 1:
            self.insertSeparator(self.count())
        self.setCurrentIndex(0)

    def set_item_enabled(self, index: int, enabled: bool) -> None:
        item = self._item(index)
        if item is not None:
            flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
            item.setFlags(item.flags() | flags if enabled else item.flags() & ~flags)

    def labels(self) -> list[str]:
        """The items that can be chosen, as shown (the list filled first, as on opening)."""
        self.refill()
        return [self.itemText(i) for i in range(self.count()) if self._choosable(i)]

    def choose(self, label: str) -> None:
        """Choose the item shown as *label*, as a click does."""
        index = next(i for i in range(self.count()) if self.itemText(i) == label and self._choosable(i))
        self._chosen(index)

    def _item(self, index: int):
        model = self.model()
        return model.item(index) if isinstance(model, QStandardItemModel) else None

    def _choosable(self, index: int) -> bool:
        item = self._item(index)
        return index > 0 and self.itemData(index) is not None and (item is None or item.isEnabled())

    # -- Opening and choosing ---------------------------------------------------

    def refill(self) -> None:
        if self._fill is None:
            return
        self._reset()
        try:
            self._fill(self)
        except Exception:  # what cannot be read: an empty list, said in it
            applogger.exception("Could not fill the list.")
        if self.count() == 1:
            self.add_header(_("Nothing yet"))
        self.setCurrentIndex(0)

    def showPopup(self) -> None:  # noqa: N802 - Qt override
        self.refill()
        # The list as wide as its longest item, though the closed box is as wide as its title.
        view = self.view()
        view.setMinimumWidth(max(self.width(), view.sizeHintForColumn(0) + 32))
        super().showPopup()

    def _chosen(self, index: int) -> None:
        data = self.itemData(index) if index > 0 else None
        self.setCurrentIndex(0)
        if callable(data):
            data()
        elif data is not None:
            self.picked.emit(str(data))
