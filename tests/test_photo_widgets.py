"""The controls that came from PhotoLibre: what they show, what they send."""
from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QPushButton

from test_widgets import heard


@pytest.fixture
def bar(program):
    from libreui.widgets.pill_bar import PillBar

    bar = PillBar()
    for group in range(3):
        if group:
            bar.separator()
        for _button in range(3):
            bar.button("open", "Open", lambda: None)
    return bar


def test_a_bar_goes_to_more_rows_and_breaks_no_group(bar) -> None:
    for width, rows in ((bar.one_row_width(), 1), (bar.one_row_width() - 1, 2), (bar.widest_group(), 3)):
        bar.fit(width)
        assert len(bar.rows) == rows and bar.width() <= width
        assert sum(len(row) for row in bar.rows) == 3


def test_the_area_is_as_tall_as_the_rows(app, bar) -> None:
    from libreui.widgets.pill_bar import PillBarArea

    area = PillBarArea(bar)
    area.show()
    area.resize(bar.one_row_width() + 100, area.height())
    app.processEvents()
    tall = area.height()
    area.resize(bar.widest_group() + 4, area.height())
    app.processEvents()
    assert area.height() == bar.height() > tall
    area.close()


def test_the_menu_of_a_bar_gives_values_and_marks_them(bar) -> None:
    picked: list = []
    button = bar.menu("open", "Size", [("Small", 1), ("Large", 2)], picked.append)
    button.menu().actions()[1].trigger()
    bar.mark(button, 1)
    assert picked == [2] and [action.isChecked() for action in button.menu().actions()] == [True, False]


def test_the_dots_hold_commands_and_light_up(bar) -> None:
    from libreui.widgets.pill_bar import MoreMenu

    more, done = MoreMenu(bar, "More"), []
    more.button("info", "Information", lambda: done.append("info")).trigger()
    more.toggle("info", "Only mine", done.append).trigger()
    assert done == ["info", True] and not more.is_active()
    more.set_active(True)
    assert more.is_active()


def test_the_icons_are_asked_again_when_the_theme_changes(program) -> None:
    from libreui.widgets.pill_bar import PillBar

    asked: list[str] = []
    bar = PillBar(icons=lambda key: asked.append(key) or QIcon())
    bar.button("mine", "Mine", lambda: None)
    bar.refresh_icons()
    assert asked == ["mine", "mine"]


def test_the_order_is_chosen_and_followed(bar) -> None:
    from libreui.widgets.pill_bar import SortButton

    sort = SortButton([(0, "Name"), (3, "Date")], bar)
    sent = heard(sort.changed)
    sort.columns[1].trigger()
    sort.directions[Qt.SortOrder.DescendingOrder].trigger()
    assert sent == [(3, Qt.SortOrder.AscendingOrder), (3, Qt.SortOrder.DescendingOrder)]
    sort.follow(7, Qt.SortOrder.AscendingOrder)  # a column the menu has not
    assert sort.column is None and len(sent) == 2 and "Other column" in sort.button.toolTip()


def test_a_card_is_a_button_with_its_words_inside(program) -> None:
    from libreui.widgets.tool_card import CARD_PICTURE, StepBar, ToolCard

    card = ToolCard(QPixmap(CARD_PICTURE, CARD_PICTURE), "Straighten", "Turns the horizon level " * 6)
    clicked = heard(card.clicked)
    card.click()
    assert card.text() == "Straighten" and len(clicked) == 1
    assert card.heightForWidth(180) > card.heightForWidth(600)
    steps = StepBar(5)
    steps.set_current(1)
    assert steps.accessibleName() == "2 / 5"
    steps.grab()


def test_a_track_has_one_button_on_or_as_many_as_wanted(program) -> None:
    from libreui.widgets.button_track import ButtonTrack

    for exclusive, on in ((True, [False, True]), (False, [True, True])):
        track = ButtonTrack(exclusive)
        buttons = [track.add(QPushButton(name)) for name in "AB"]
        for button in buttons:
            button.click()
        assert [button.isChecked() for button in buttons] == on


def test_the_x_of_the_search_is_there_for_the_filters_too(program) -> None:
    from libreui.widgets.search_field import FilterSearchField

    field = FilterSearchField("Search", "Clear")
    cleared = heard(field.cleared)
    clear = field.actions()[1]
    assert not clear.isVisible()
    field.set_filtered(True)
    assert clear.isVisible()
    clear.trigger()
    assert cleared == [()]
    field.set_filtered(False)
    field.setText("sea")
    assert clear.isVisible()


def test_a_badge_comes_and_goes(program) -> None:
    from libreui.widgets.nav_bar import NavBarItem, NavigationBar

    header = QLabel("Preview")
    bar = NavigationBar({"": {"one": NavBarItem("One", QIcon(), QLabel("1"), "The first")}}, panel_header=header)
    assert bar.panels.isAncestorOf(header)
    bar.set_badge("one", "3", tip="Three to look at")
    badge = bar.button("one").findChild(QLabel, "navBadge")
    assert badge.text() == "3" and bar.button("one").toolTip() == "The first\nThree to look at"
    bar.set_badge("one")
    assert badge.isHidden() and bar.button("one").toolTip() == "The first"
    bar.set_badge("nowhere", "1")


@pytest.fixture
def view(app, program):
    from libreui.widgets.image_view import ImageView

    view = ImageView()
    view.resize(400, 300)
    view.show()
    image = QImage(200, 150, QImage.Format.Format_RGB32)
    image.fill(QColor("grey"))
    view.set_image(image, 2000)
    app.processEvents()
    yield view
    view.close()


def test_the_picture_is_fitted_and_zoomed(view) -> None:
    assert view.fitted and view.sceneRect().size().toSize() == QSize(2000, 1500)
    before = view.zoom_level()
    view.zoom(2)
    assert not view.fitted and view.zoom_level() == pytest.approx(before * 2)
    view.actual()
    assert view.zoom_level() == pytest.approx(1 / view.devicePixelRatioF())


def test_a_mark_is_clicked_the_smallest_first(view) -> None:
    from libreui.widgets.image_view import ImageMark

    clicked = heard(view.mark_clicked)
    view.set_marks([ImageMark("large", (0, 0, 1, 1)), ImageMark(0, (0.4, 0.4, 0.2, 0.2), "Ada"),
                    ImageMark("cropped away", (1.2, 0, 0.1, 0.1))])
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(1000, 750))
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(100, 100))
    assert clicked == [(0,), ("large",)]
    view.clear()
    assert view.mark_at(QPoint(200, 150)) is None


def test_a_crop_is_drawn_and_a_click_is_not_one(view) -> None:
    cropped = heard(view.cropped)
    view.set_cropping(True)
    port, left = view.viewport(), Qt.MouseButton.LeftButton
    QTest.mouseClick(port, left, pos=view.mapFromScene(500, 500))
    assert cropped == []
    QTest.mousePress(port, left, pos=view.mapFromScene(500, 375))
    QTest.mouseMove(port, view.mapFromScene(1500, 1125))
    QTest.mouseRelease(port, left, pos=view.mapFromScene(1500, 1125))
    assert cropped[0] == pytest.approx((0.25, 0.25, 0.75, 0.75), abs=0.02)


def test_the_histogram_is_not_flattened_by_a_spike(program) -> None:
    from libreui.widgets.image_view import Histogram

    histogram = Histogram()
    histogram.set_counts([[100_000] + [10] * 254 + [100_000]] * 3)
    assert histogram._top == 10
    histogram.grab()
    histogram.set_counts(None)
    histogram.grab()


def test_a_dialog_of_cards_puts_its_buttons_in_order(program) -> None:
    from libreui.dialogs.card_dialog import CardDialog
    from libreui.widgets.data_table import data_table, square_toggle_icon

    dialog = CardDialog(None, "Events", "medium")
    table = data_table(["Event", "Photos"], rows=2)
    dialog.add_card("Found", stretch=1).layout().addWidget(table)
    help_button = dialog.add_button("Help", left=True)
    dialog.add_cancel()
    ok = dialog.add_ok("Delete", destructive=True)
    row = dialog.buttons_row
    words = [row.itemAt(place).widget().text() for place in range(row.count()) if row.itemAt(place).widget()]
    assert words == ["Help", "Cancel", "Delete"] and row.indexOf(help_button) == 0
    assert ok.property("destructive") and not ok.isDefault()
    assert not square_toggle_icon(opened=False, color=QColor("black")).isNull()
    ok.click()
    assert dialog.result() == CardDialog.DialogCode.Accepted


def test_every_token_of_the_new_rules_is_resolved(app, program) -> None:
    import libreui

    for style in ("macos_native", "fluent_win11", "linux"):
        for appearance in ("light", "dark"):
            libreui.set_appearance(app, appearance, style)
            sheet = app.styleSheet()
            assert "#pillBar" in sheet and "@" not in sheet[sheet.index("#buttonTrack"):]


def test_a_dense_off_centre_glyph_keeps_its_size_when_tinted(program):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPixmap, QPainter

    from libreui.styles.icons import _opaque_bounding_rect, _tinted_pixmap

    source = QPixmap(60, 60)
    source.fill(Qt.GlobalColor.transparent)
    painter = QPainter(source)
    painter.fillRect(4, 4, 40, 40, QColor("black"))
    painter.end()
    source.setDevicePixelRatio(3)
    ink = _opaque_bounding_rect(_tinted_pixmap(source, 20, "#ff0000", ratio=3.0))
    assert (ink.width(), ink.height()) == (40, 40)
    assert (ink.x(), ink.y()) == (10, 10)
