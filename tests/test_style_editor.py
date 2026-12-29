"""The style editor, and the gallery it is opened from."""
from __future__ import annotations

import shutil

import pytest
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QMessageBox

import libreui


@pytest.fixture
def editor(app, program, tmp_path, monkeypatch):
    """The editor on copies of the sheets: the package's own are never written."""
    from libreui.dialogs import style_editor

    libreui.set_appearance(app, "light", "fluent_win11")
    folder = tmp_path / "styles"
    folder.mkdir()
    for sheet in style_editor.STYLES_DIR.glob("*.qss"):
        shutil.copy2(sheet, folder)
    monkeypatch.setattr(style_editor, "STYLES_DIR", folder)
    dialog = style_editor.StyleEditorDialog()
    yield dialog
    dialog.deleteLater()


@pytest.mark.parametrize("style", ["macos_native", "linux", "fluent_win11"])
@pytest.mark.parametrize("appearance", ["light", "dark"])
def test_apply_is_the_style_with_the_edit_and_close_undoes_it(app, editor, boxes, style, appearance) -> None:
    editor.show()
    before = app.styleSheet()
    editor.style_choice.setCurrentIndex(editor.style_choice.findData(style))
    editor.appearance.setCurrentIndex(editor.appearance.findData(appearance))
    editor.editor.appendPlainText("QLabel#probe { color: rgba(@SHADOW_RGB@, 0.5); }")
    editor.apply()
    applied = app.styleSheet()
    assert "QLabel#probe" in applied and "@SHADOW_RGB@" not in applied
    assert (app.palette().window().color().lightness() < 128) == (appearance == "dark")
    editor.close()
    assert boxes and app.styleSheet() == before


def test_it_opens_on_the_style_in_use(editor) -> None:
    assert editor.style_choice.currentData() == "fluent_win11" and editor.appearance.currentData() == "light"


def test_save_keeps_the_one_before(editor) -> None:
    path = editor._path
    old = path.read_text(encoding="utf-8")
    editor.editor.setPlainText("QLabel { color: red; }")
    assert editor.unsaved() == [path]
    editor.save()
    assert path.read_text(encoding="utf-8") == "QLabel { color: red; }"
    assert path.with_suffix(".qss.bak").read_text(encoding="utf-8") == old
    assert editor.unsaved() == []


def test_an_edit_survives_a_look_at_another_style(editor, boxes) -> None:
    boxes.answer = QMessageBox.StandardButton.No
    editor.style_choice.setCurrentIndex(editor.style_choice.findData("fluent_win11"))
    editor.editor.setPlainText("QLabel {}")
    editor.style_choice.setCurrentIndex(editor.style_choice.findData("macos_native"))
    assert editor.editor.toPlainText() != "QLabel {}"
    editor.style_choice.setCurrentIndex(editor.style_choice.findData("fluent_win11"))
    assert editor.editor.toPlainText() == "QLabel {}"
    editor.show()
    editor.close()
    assert editor.isVisible()  # "No": still there, with the edit


def test_the_gallery_starts_an_example_and_opens_the_editor(app, program, wait_for) -> None:
    import gallery
    from libreui import config

    config.configure("probe", actions=gallery.ACTIONS, messages=gallery.MESSAGES,
                     settings_file=program / "settings.json")
    window = gallery.Gallery()
    window.show()
    assert all((gallery.Path(gallery.__file__).parent / f"{name}.py").is_file() for name, _title, _hint in gallery.EXAMPLES)
    process = window.start_example("minimal")
    wait_for(lambda: process.state() == QProcess.ProcessState.Running)
    window.navigation.action_clicked.emit("style_editor")
    editor = window.open_style_editor()
    assert editor.isVisible() and not editor.isModal()
    window.close()
    assert process.state() == QProcess.ProcessState.NotRunning and not editor.isVisible()
    window.deleteLater()
