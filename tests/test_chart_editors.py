"""The editors of what matplotlib draws: a marker, an effect, the property cycle, a dictionary; and its canvas."""
from __future__ import annotations

import pytest

pytest.importorskip("matplotlib")

from matplotlib.lines import Line2D

from libreui import config
from libreui.utils import markers

CYCLE = "cycler('color', ['000000', 'D55E00']) + cycler('linestyle', ['-', '--'])"


@pytest.fixture
def chooser(app, program):
    from libreui.widgets.marker_combo import MarkerStyleCombo
    from libreui.widgets.style_chooser import SYMBOLS, StyleChooser

    combo = MarkerStyleCombo()
    made = StyleChooser(combo, is_custom=markers.is_custom, select=combo.set_current_marker, hint="", symbols=SYMBOLS,
                        shapes=True, paths=True)
    made.marker = combo.current_marker
    return made


def test_a_marker_chosen_in_each_way_is_drawn(chooser) -> None:
    from libreui.widgets import style_chooser as kinds

    for kind in (kinds.SYMBOL, kinds.SHAPE, kinds.PATH):
        chooser.kind_combo.setCurrentIndex(chooser.kind_combo.findData(kind))
        assert markers.is_custom(chooser.marker()), kind
        Line2D([0, 1], [0, 1], marker=markers.to_matplotlib(chooser.marker()))
    chooser.kind_combo.setCurrentIndex(chooser.kind_combo.findData(kinds.SHAPE))
    chooser.shape_fields.sides.setValue(7)
    assert markers.shape_of(chooser.marker())[0] == 7


def test_with_nowhere_to_keep_markers_there_is_no_saved_choice(chooser) -> None:
    from libreui.widgets import style_chooser as kinds

    assert chooser.kind_combo.findData(kinds.SAVED) < 0 and chooser.kind_combo.findData(kinds.PICTURE) < 0


def test_a_path_is_typed_or_refused(app, program) -> None:
    from libreui.widgets.path_editor import PathEditor

    editor, sent = PathEditor(), []
    editor.changed.connect(sent.append)
    editor.line.setText("M0,0 L10,0 L5,8 Z")
    editor.apply_typed()
    editor.line.setText("nonsense")
    editor.apply_typed()
    assert sent == ["M0,0 L10,0 L5,8 Z"] == [editor.text()]


def test_an_effect_is_built_shown_and_drawn(app, program) -> None:
    from libreui.dialogs.path_effect_dialog import PathEffectDialog
    from libreui.utils import path_effects
    from libreui.widgets.path_effect_combo import path_effect_preview_icon

    dialog = PathEffectDialog("outline(3, white)")
    assert path_effects.is_valid(dialog.effect()) and "outline(3" in dialog.effect()
    assert len(path_effects.to_matplotlib(dialog.effect())) == 2
    assert not path_effect_preview_icon(dialog.effect()).isNull()
    dialog.close()


def test_the_cycle_editor_offers_the_programs_styles_or_matplotlibs(app, program, tmp_path, monkeypatch) -> None:
    from libreui.dialogs import cycler_editor

    cycler_editor._styles_with_colours.cache_clear()
    names = [name for name, _colours in cycler_editor._styles_with_colours()]
    assert "ggplot" in names
    (tmp_path / "Mine.mplstyle").write_text("axes.prop_cycle: cycler('color', ['ff0000', '00ff00'])\n", encoding="utf-8")
    monkeypatch.setattr(config, "mplstyles_dir", lambda: tmp_path)
    cycler_editor._styles_with_colours.cache_clear()
    assert [name for name, _colours in cycler_editor._styles_with_colours()] == ["Mine"]
    cycler_editor._styles_with_colours.cache_clear()
    dialog = cycler_editor.CyclerEditorDialog(CYCLE)
    assert (dialog.table.rowCount(), dialog.table.columnCount(), dialog.cycle_text()) == (2, 2, CYCLE)
    dialog.close()
    cycler_editor._styles_with_colours.cache_clear()


def test_the_table_of_properties_knows_the_kind_of_each(app, program) -> None:
    from libreui.widgets.dictionary_editor import DictEditorPanel

    panel = DictEditorPanel({"color": {"default": "red"}, "linestyle": {"default": "-"}, "alpha": {"default": 0.5}})
    assert [panel.kind_for_key(key) for key in ("color", "linestyle", "alpha")] == ["color", "linestyle", "number"]
    sent = []
    panel.valuesChanged.connect(sent.append)
    panel.set_value_for_key("linestyle", "--")
    assert sent[-1] == panel.get_values() == {"color": "red", "linestyle": "--", "alpha": 0.5}
    panel.reset_to_defaults()
    assert panel.get_values()["linestyle"] == "-"


def test_a_burst_of_resizes_is_drawn_once(app, program, wait_for) -> None:
    from matplotlib.figure import Figure

    from libreui.widgets.mpl_canvas import ChartCanvas

    canvas, settled = ChartCanvas(Figure()), []
    canvas.resize_settled.connect(lambda: settled.append(True))
    canvas.resize(300, 200)
    canvas.show()
    canvas.draw()
    for width in range(310, 400, 10):
        canvas.resize(width, 200)
        app.processEvents()
    assert canvas.resize_deferred and settled == []
    wait_for(lambda: settled)
    assert not canvas.resize_deferred and settled == [True]
    canvas.close()
