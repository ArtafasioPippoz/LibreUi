"""Each example does what it says, and starts as a program of its own."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
PROGRAMS = sorted(path.stem for path in EXAMPLES.glob("*.py") if path.stem not in ("_start", "minimal"))


@pytest.mark.parametrize("name", PROGRAMS)
def test_the_example_starts_and_draws_itself(name: str, tmp_path) -> None:
    if name == "colors_and_fonts":
        pytest.importorskip("matplotlib")
    picture = tmp_path / "shot.png"
    done = subprocess.run([sys.executable, "-B", str(EXAMPLES / f"{name}.py"), "--shot", str(picture)], cwd=tmp_path,
                          capture_output=True, text=True, timeout=60, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
    assert done.returncode == 0 and picture.stat().st_size > 1000, done.stderr
    assert "Traceback" not in done.stderr


def test_minimal_counts(program) -> None:
    import minimal

    window = minimal.make_window()
    window.add.click()
    window.add.click()
    assert window.count.text() == "2"


def test_the_dialog_remembers_what_was_typed(program, boxes) -> None:
    import settings_dialog
    from libreui import config

    config.configure("probe", messages=settings_dialog.MESSAGES, settings_file=program / "settings.json")
    from libreui.utils import messages

    messages._cache = None
    dialog = settings_dialog.make_dialog()
    dialog.export()
    assert boxes == ["Give the export a name."]
    dialog.name.setText("report")
    dialog.kind.setCurrentText("SVG")
    dialog.copies.setValue(3)
    dialog.open_after.setChecked(True)
    assert dialog.summary.text() == "report.svg × 3"
    dialog.export()
    assert boxes[-1] == "“report” exported, 3 copies."

    again = settings_dialog.make_dialog()
    assert (again.name.text(), again.kind.currentText(), again.copies.value(), again.open_after.isChecked()) == \
        ("report", "SVG", 3, True)
    again.forget()
    assert settings_dialog.make_dialog().name.text() == ""


def test_the_work_ends_is_stopped_or_fails(program, wait_for, monkeypatch) -> None:
    import background_and_log
    from libreui import logger

    monkeypatch.setattr(background_and_log, "STEPS", 2)
    window = background_and_log.Window()
    window.start()
    assert not window.start_button.isEnabled() and window.stop_button.isEnabled()
    wait_for(lambda: not window.task.running)
    assert window.result.text() == "2 steps of 2" and window.start_button.isEnabled()

    monkeypatch.setattr(background_and_log, "STEPS", 1000)
    window.start()
    window.stop()
    wait_for(lambda: not window.task.running)
    assert int(window.result.text().split()[0]) < 1000

    window._run(window._broken)
    wait_for(lambda: not window.task.running)
    assert window.result.text() == "Failed: the example's own error"
    assert "The work failed: the example's own error" in logger.LOG_FILE.read_text(encoding="utf-8")
    window.close()


def test_the_actions_are_in_italian(app, program) -> None:
    import translated
    from libreui import config, i18n

    config.configure("probe", actions=translated.ACTIONS)
    i18n.set_translator(translated.italian)
    try:
        window = translated.make_window()
        assert [button.text() for button in window.buttons] == ["Annaffia", "Salva", "Elimina"]
        window.buttons[0].click()
        assert window.statusBar().currentMessage() == "Annaffiate 1 volte"
    finally:
        i18n.set_translator(None)


def test_the_sample_follows_the_colours(program) -> None:
    pytest.importorskip("matplotlib")
    import colors_and_fonts

    window = colors_and_fonts.Window()
    assert "color: #1f77b4" in window.sample.styleSheet().lower()
    window.text_color.set_current_hex("#d62728")
    assert "color: #d62728" in window.sample.styleSheet().lower()


def test_the_gallery_shows_every_page(app, program) -> None:
    import gallery
    from libreui import config

    config.configure("probe", actions=gallery.ACTIONS, messages=gallery.MESSAGES)
    window = gallery.Gallery()
    window.show()
    for key in ("lists", "fields", "editors", "cards"):
        assert window.navigation.select(key)
        app.processEvents()
        assert not window.grab().isNull()
    window.pick.choose(window.pick.labels()[0])
    assert window.notes.toPlainText() == "Hello! "
    window._add_object("note")
    assert len(window.objects.names()) == 3
    window._delete_objects()
    assert len(window.objects.names()) == 2
    dialog = window.settings_dialog()
    dialog.show()
    app.processEvents()
    dialog.close()
    from libreui.dialogs.log_viewer import LogViewerDialog

    viewer = LogViewerDialog(window)
    assert "probe.log" in viewer._caption.text()
    viewer.close()
    window.close()
