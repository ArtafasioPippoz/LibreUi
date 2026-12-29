"""A spin box for any number, shown as it is written: 2, 0.25, 1e-06 - not 2.000000."""
from __future__ import annotations

from PySide6.QtWidgets import QAbstractSpinBox, QDoubleSpinBox, QSizePolicy, QWidget

#: How far a value may go: wide, and still a number a spin box can show.
LIMIT = 1e12


class NumberBox(QDoubleSpinBox):
    """The steps follow the size of the number; as wide as a usual number, wider when there is room."""

    def __init__(self, parent: QWidget | None = None, value: float = 0.0) -> None:
        super().__init__(parent)
        self.setRange(-LIMIT, LIMIT)
        self.setDecimals(10)
        self.setStepType(QAbstractSpinBox.StepType.AdaptiveDecimalStepType)
        self.setValue(float(value))
        # Qt sizes a spin box for its longest possible number - twelve digits and ten decimals here, a third of
        # a panel: as wide as a usual number instead (and its arrows). With no arrows (NoButtons) the macOS sheet
        # gave the edit field a width of 1: the number was there, not shown.
        self.setMinimumWidth(self.fontMetrics().horizontalAdvance("-00000.00") + 34)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def textFromValue(self, value: float) -> str:  # noqa: N802 - Qt override
        return self.locale().toString(float(value), "g", 10)
