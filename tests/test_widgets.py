"""The controls one by one: what they show, what they send."""
from __future__ import annotations

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QCheckBox, QLabel, QLineEdit, QSpinBox, QWidget


def heard(signal) -> list:
    """What *signal* sends from now on."""
    got: list = []
    signal.connect(lambda *values: got.append(values))
    return got


def test_the_navigation_bar_shows_pages_and_sends_actions(program) -> None:
    from libreui.widgets.nav_bar import NavBarItem, NavigationBar

    first, second = QLabel("1"), QLabel("2")
    bar = NavigationBar({"Pages": {"one": NavBarItem("One", QIcon(), first), "two": NavBarItem("Two", QIcon(), second),
                                   "go": NavBarItem("Go", QIcon(), None)}})
    clicked = heard(bar.action_clicked)
    assert bar.select("two") and bar.selected_key == "two"
    assert not second.isHidden()
    bar.button("go").click()
    assert clicked == [("go",)]
    assert not bar.select("nowhere")


def test_a_capsule_holds_buttons_and_presses_them(program) -> None:
    from libreui.widgets.capsule import Capsule

    pressed = []
    capsule = Capsule(None)
    capsule.add_button(QIcon(), "Up", lambda: pressed.append("up"))
    capsule.add_line()
    capsule.add_button(QIcon(), "Down", lambda: pressed.append("down"))
    for button in capsule.buttons():
        button.click()
    assert pressed == ["up", "down"]


def test_the_inspector_changes_page_and_hides_rows(program) -> None:
    from libreui.widgets.inspector import InspectorForm, InspectorPages

    pages = InspectorPages()
    changed = heard(pages.currentChanged)
    for title in ("General", "Text"):
        pages.addTab(QWidget(), title)
    pages.setCurrentIndex(1)
    assert pages.count() == 2 and pages.currentIndex() == 1 and changed[-1] == (1,)

    form = InspectorForm()
    spin, check = QSpinBox(), QCheckBox()
    form.add_row("Width", spin, "In pixels")
    form.add_row("Bold", check)
    assert spin.toolTip() == "In pixels"
    form.set_row_visible(0, False)
    assert spin.isHidden() and not check.isHidden()


def test_a_section_left_closed_is_found_closed(program) -> None:
    from libreui.widgets.inspector import InspectorCard

    assert not InspectorCard(None, "Size", "probe.size").body.isHidden()
    assert InspectorCard(None, "More", "probe.more", collapsed=True).body.isHidden()


def test_the_list_of_objects_asks_to_add_and_delete(program) -> None:
    from libreui.widgets.object_list import ObjectKind, ObjectList

    objects = ObjectList([ObjectKind("note", QIcon(), "Add a note")], None, name="Objects")
    added, deleted = heard(objects.add_requested), heard(objects.delete_requested)
    objects.set_objects([(("note", 0), "First", ""), (("note", 1), "Second\nline", "")])
    assert objects.names() == ["First", "Second line"] and not objects.delete_button.isEnabled()
    objects.select([("note", 1)])
    assert objects.selected() == [("note", 1)]
    objects.delete_button.click()
    objects.add_actions["note"].trigger()
    assert deleted == [()] and added == [("note",)]
    objects.set_objects([(("note", 0), "Renamed", ""), (("note", 1), "Second", "")])
    assert objects.selected() == [("note", 1)]  # the same objects: what was chosen stays


def test_a_menu_of_icons_gives_the_value(program) -> None:
    from libreui.widgets.icon_combo import IconComboBox

    combo = IconComboBox(entries=[("Circle", "o"), ("Square", "s")], icon_for=lambda _value: QIcon())
    assert combo.set_current_value("s") and combo.current_value() == "s" and combo.currentText() == "Square"
    assert not combo.set_current_value("?") and combo.current_value() == "s"


def test_pairs_go_two_to_a_row_when_there_is_room(app, program) -> None:
    from libreui.widgets.pair_grid import PairGrid

    holder = QWidget()  # a window of its own would not go under the width of its fields
    grid = PairGrid([(QLabel(name), QLineEdit()) for name in ("A", "B")], holder)
    fields = grid.findChildren(QLineEdit)
    for field in fields:
        field.setMinimumWidth(100)
    grid.resize(1200, 120)
    holder.show()
    app.processEvents()
    assert fields[0].y() == fields[1].y()
    grid.resize(120, 200)
    app.processEvents()
    assert fields[0].y() != fields[1].y()
    holder.close()


def test_a_question_is_answered(program, boxes) -> None:
    from PySide6.QtWidgets import QMessageBox

    from libreui.utils.messages import ask

    assert ask(None, "probe.hello", name="Ada") and boxes == ["Hello, Ada."]
    boxes.answer = QMessageBox.StandardButton.No
    assert not ask(None, "probe.hello", name="Ada")


def test_no_window_is_larger_than_its_screen(app, program) -> None:
    from libreui.utils.screen_fit import fit_on_show

    window = QWidget()
    window.resize(9000, 9000)
    fit_on_show(window)
    window.show()
    app.processEvents()
    room = window.screen().availableGeometry()
    assert window.width() <= room.width() and window.height() <= room.height()
    window.close()


def test_a_mac_button_has_no_room_for_an_icon_and_a_windows_one_shows_it(app, program) -> None:
    from PySide6.QtGui import QPixmap

    import libreui
    from libreui.styles.style import create_action_button

    pixmap = QPixmap(16, 16)
    pixmap.fill()
    libreui.set_appearance(app, style="macos_native")
    box = QWidget()
    button = create_action_button(box, "save", None, presentation=(QIcon(pixmap), "Save", ""))
    bare = create_action_button(box, "save", None, presentation=(QIcon(), "Save", ""))
    assert button.icon().isNull() and button.sizeHint() == bare.sizeHint()
    libreui.set_appearance(app, style="fluent_win11")
    assert not button.icon().isNull()
    libreui.set_appearance(app, style="macos_native")
    assert button.icon().isNull()
