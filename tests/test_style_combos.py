"""The menus of line styles, markers, hatches, joins, caps and colormaps."""
from __future__ import annotations

import pytest

pytest.importorskip("matplotlib")

from matplotlib.lines import Line2D
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QInputDialog

import libreui
from libreui.utils import dashes, markers


def _ink(combo, index: int) -> int:
    """How light the darkest-to-see pixel of an entry's preview is: its most opaque one."""
    image = combo.itemIcon(index).pixmap(QSize(28, 14), 2.0).toImage()
    pixels = [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]
    return max(pixels, key=lambda colour: colour.alpha()).lightness()


def test_every_line_style_and_marker_is_one_matplotlib_draws(app, program) -> None:
    from libreui.widgets import line_combo, marker_combo

    for _label, value in line_combo._ENTRIES:
        if value not in ("default", line_combo.CUSTOM):
            Line2D([0, 1], [0, 1], linestyle=dashes.to_matplotlib(value))
    for _label, value in marker_combo._ENTRIES:
        if value not in ("default", marker_combo.CUSTOM):
            Line2D([0, 1], [0, 1], marker=markers.to_matplotlib(value))


def test_a_pattern_is_found_however_written_and_a_new_one_added(app, program) -> None:
    from libreui.widgets.line_combo import LineStyleCombo

    combo = LineStyleCombo()
    count = combo.count()
    assert combo.set_current_linestyle("(0,(1,10))") and combo.currentText() == "Loosely dotted"
    assert combo.count() == count
    assert combo.set_current_linestyle("..--") and combo.current_linestyle() == "..--"
    assert combo.count() == count + 1
    assert not combo.set_current_linestyle("nonsense")


@pytest.mark.parametrize(("typed", "expected"), [("★", "★"), ("nonsense", "o")])
def test_a_marker_of_ones_own(app, program, monkeypatch, typed, expected) -> None:
    from libreui.widgets.marker_combo import CUSTOM, MarkerStyleCombo

    combo = MarkerStyleCombo()
    combo.set_current_marker("o")
    monkeypatch.setattr(QInputDialog, "getText", lambda *_args, **_kwargs: (typed, True))
    combo._choose_from_grid(combo.findData(CUSTOM))
    assert combo.current_marker() == expected


def test_the_markers_open_as_a_grid(app, program) -> None:
    from libreui.widgets.marker_combo import MarkerStyleCombo

    combo = MarkerStyleCombo()
    combo.show()
    combo.showPopup()
    assert len(combo._grid.buttons) == combo.count()
    combo._grid.buttons[combo.findData("s")].click()
    assert combo.current_marker() == "s"
    combo.hidePopup()


def test_hatches_colormaps_joins_and_caps(app, program) -> None:
    from libreui.widgets.colormap_combo import ColormapCombo
    from libreui.widgets.edge_style_combo import CapStyleCombo, JoinStyleCombo
    from libreui.widgets.hatch_combo import HatchStyleCombo

    hatch, colormap = HatchStyleCombo(), ColormapCombo()
    for text in ("/", "//x"):
        hatch.set_current_hatch(text)
        assert hatch.current_hatch() == text
    for text in ("viridis", "viridis_r"):
        colormap.set_current_colormap(text)
        assert colormap.current_colormap() == text
    assert JoinStyleCombo().set_current_value("bevel") and CapStyleCombo().set_current_value("projecting")


def test_the_previews_follow_the_theme(app, program) -> None:
    from libreui.widgets.line_combo import LineStyleCombo

    libreui.set_appearance(app, "light")
    combo = LineStyleCombo()
    combo.set_current_linestyle("..--")  # an entry added later too
    combo.show()
    rows = combo.findData("-"), combo.findData("..--")
    try:
        assert all(_ink(combo, row) < 100 for row in rows)
        libreui.set_appearance(app, "dark")
        app.processEvents()
        assert all(_ink(combo, row) > 180 for row in rows)
        libreui.set_appearance(app, "light")
        app.processEvents()
        assert all(_ink(combo, row) < 100 for row in rows)
    finally:
        combo.deleteLater()


def test_a_font_being_typed_outlives_a_change_of_theme(app, program) -> None:
    from libreui.widgets.font_combo import MatplotlibFontCombo

    combo = MatplotlibFontCombo()
    combo.show()
    combo.setEditText("Not a font")
    libreui.set_appearance(app, "dark")
    app.processEvents()
    assert combo.current_font() == "Not a font"
    combo.deleteLater()
