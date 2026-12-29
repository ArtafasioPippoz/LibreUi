"""The fields that fit what is written in them, the list that is a menu, the arrows, the strip, the restart."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QHBoxLayout, QWidget


def test_the_text_box_grows_and_stops(app, program) -> None:
    from libreui.widgets.growing_text import GrowingText

    box = GrowingText(least=2, most=5)
    box.show()
    empty = box.height()
    line = box.fontMetrics().lineSpacing()
    box.setPlainText("1\n2")
    assert box.height() == empty
    box.setPlainText("1\n2\n3\n4")
    assert box.height() == empty + 2 * line
    box.setPlainText("\n" * 30)
    assert box.height() == empty + 3 * line
    box.close()


def test_a_number_is_shown_as_it_is_written(app, program) -> None:
    from PySide6.QtCore import QLocale

    from libreui.widgets.number_box import NumberBox

    box = NumberBox()
    box.setLocale(QLocale.c())
    for value, text in ((2.0, "2"), (0.25, "0.25"), (1e-06, "1e-06")):
        box.setValue(value)
        assert (box.value(), box.text()) == (value, text)


def test_the_list_is_filled_on_opening_and_goes_back_to_its_title(app, program) -> None:
    from libreui.widgets.pick_list import PickList

    names, sent, run = ["a"], [], []

    def fill(pick: PickList) -> None:
        pick.add_header("Names")
        for name in names:
            pick.add(name, name.upper())
        pick.add("Do it", lambda: run.append(True))

    pick = PickList(None, "Insert", "", fill)
    pick.picked.connect(sent.append)
    assert pick.labels() == ["a", "Do it"]
    names.append("b")
    assert pick.labels() == ["a", "b", "Do it"]
    pick.choose("b")
    pick.choose("Do it")
    assert (sent, run, pick.currentText()) == (["B"], [True], "Insert")


def test_a_list_that_cannot_be_filled_says_so(app, program) -> None:
    from libreui.widgets.pick_list import PickList

    def fill(_pick: PickList) -> None:
        raise OSError("gone")

    pick = PickList(None, "Insert", "", fill)
    assert pick.labels() == [] and pick.itemText(1) == "Nothing yet"


def test_the_arrows_step_and_stop_at_the_ends(app, program) -> None:
    from libreui.widgets.stepper import Stepper

    stepper, steps = Stepper(next_tip="Next page"), []
    stepper.step.connect(steps.append)
    stepper.set_position(0, 2)
    assert (stepper._previous.isEnabled(), stepper._next.isEnabled()) == (False, True)
    stepper._next.click()
    stepper.set_position(1, 2)
    stepper._previous.click()
    assert steps == [1, -1] and not stepper._next.isEnabled() and stepper._next.toolTip() == "Next page"


def test_the_strip_scrolls_only_when_narrow(app, program) -> None:
    from libreui.widgets.navigation_strip import NavigationStrip

    window = QWidget()
    pill = QWidget()
    pill.setMinimumSize(400, 30)
    pill.sizeHint = lambda: pill.minimumSize()
    strip = NavigationStrip(pill, window)
    layout = QHBoxLayout(window)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(strip)
    window.resize(200, 40)
    window.show()
    app.processEvents()
    assert strip._forward.isVisible() and strip._forward.isEnabled() and not strip._back.isEnabled()
    strip._forward.click()
    assert strip._back.isEnabled()
    window.resize(500, 40)
    app.processEvents()
    assert not strip._forward.isVisible()
    window.close()


def test_the_lights_close_and_leave(app, program) -> None:
    from libreui.widgets.full_screen_lights import FullScreenLights

    done, window = [], QWidget()
    lights = FullScreenLights(window, lambda: done.append("close"), lambda: done.append("leave"))
    lights.close_light.click()
    lights.minimize_light.click()
    lights.leave_light.click()
    assert done == ["close", "leave"]


def test_the_program_starts_again_only_once_it_quits(monkeypatch) -> None:
    from types import SimpleNamespace

    from libreui.utils import restart

    started, asked, done = [], [], []
    quitting = SimpleNamespace(connect=asked.append)
    fake = SimpleNamespace(aboutToQuit=quitting, closeAllWindows=lambda: done.append("closed"),
                           quit=lambda: done.append("quit"))
    monkeypatch.setattr(restart, "QApplication", SimpleNamespace(instance=lambda: fake))
    monkeypatch.setattr(restart.subprocess, "Popen", lambda command, **_options: started.append(command))
    restart.restart()
    assert done == ["closed", "quit"] and started == []
    asked[0]()
    assert started[0][0] == sys.executable
