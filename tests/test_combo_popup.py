"""The list a combo box opens has one frame: its container's card, the window see-through, the list with none."""
from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox

import libreui


@pytest.mark.parametrize("appearance", ["light", "dark"])
def test_the_linux_styles_list_has_one_frame(app, program, appearance) -> None:
    libreui.set_appearance(app, appearance, "linux")
    combo = QComboBox()
    combo.addItems(["One", "Two", "Three"])
    combo.show()
    combo.showPopup()
    container = combo.view().parentWidget()
    try:
        app.processEvents()
        assert container.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        picture = container.grab().toImage()
        x, ratio = picture.width() // 2, picture.devicePixelRatio()
        ground = picture.pixelColor(x, round(3 * ratio))
        colours = [picture.pixelColor(x, y) for y in range(round(5 * ratio))]
        # Down from the top edge: the border, then the card's ground and nothing else.
        first = colours.index(ground)
        assert first <= 2 * ratio and all(colour == ground for colour in colours[first:])
    finally:
        combo.hidePopup()
        combo.deleteLater()


@pytest.mark.parametrize("style", ["macos_native", "linux", "fluent_win11"])
@pytest.mark.parametrize("editable", [False, True])
def test_a_list_made_in_another_style_has_its_card_with_clear_corners(app, program, style, editable) -> None:
    libreui.set_appearance(app, "light", "fluent_win11" if style != "fluent_win11" else "linux")
    combo = QComboBox()
    combo.setEditable(editable)
    combo.addItems(["One", "Two", "Three"])
    combo.show()
    libreui.set_appearance(app, "light", style)
    combo.showPopup()
    container = combo.view().parentWidget()
    try:
        app.processEvents()
        picture = container.grab().toImage()
        assert picture.pixelColor(picture.width() // 2, 4).alpha() == 255
        assert picture.pixelColor(0, 0).alpha() == 0
    finally:
        combo.hidePopup()
        combo.deleteLater()


@pytest.mark.parametrize("style", ["macos_native", "linux", "fluent_win11"])
def test_the_rows_of_a_list_do_not_overlap(app, program, style) -> None:
    libreui.set_appearance(app, "light", style)
    combo = QComboBox()
    combo.addItems(["MMMM"] * 4)
    combo.show()
    combo.showPopup()
    try:
        app.processEvents()
        # From a picture: asking the list where a row is would place them all again.
        picture = combo.view().parentWidget().grab().toImage()
        x_range = range(10, picture.width() - 10)
        ground = picture.pixelColor(picture.width() // 2, picture.height() - 4)
        written = [any(picture.pixelColor(x, y).lightness() < 90 for x in x_range) for y in range(picture.height())]
        assert ground.lightness() > 200
        last = max(y for y, ink in enumerate(written) if ink)
        assert picture.height() - last < 30 * picture.devicePixelRatio()  # the last row is at the foot: 50 or more if they overlap
    finally:
        combo.hidePopup()
        combo.deleteLater()
