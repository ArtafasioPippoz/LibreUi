"""LibreUi Gallery: every control of libreui in one program, its look edited while it runs.

    python examples/gallery.py [--style fluent_win11] [--appearance dark] [--page menus] [--shot picture.png]

It keeps its settings and its log in a temporary folder, so trying it leaves nothing behind.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run from the source folder, not installed

from libreui.utils.qt_plugins import ensure_visible_plugins

ensure_visible_plugins()  # macOS, an environment in a hidden folder: before any Qt widget module

from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import libreui

ACTIONS = {
    "greet": {"text": "Greet", "description": "Say hello", "SFSymbol": "hand.wave", "SegoeFluent": "E76E",
              "ThemeIcon": "face-smile"},
    "home": {"text": "Home", "description": "The first page", "SFSymbol": "house", "SegoeFluent": "E80F",
             "ThemeIcon": "go-home"},
    "menus": {"text": "Menus", "description": "Menus with pictures", "SFSymbol": "filemenu.and.selection",
              "SegoeFluent": "E70D", "ThemeIcon": "view-list-details"},
    "fields": {"text": "Fields", "description": "Numbers, notes and steps", "SFSymbol": "character.cursor.ibeam",
               "SegoeFluent": "E8D2", "ThemeIcon": "edit-rename"},
    "editors": {"text": "Editors", "description": "Markers, effects, cycles, properties",
                "SFSymbol": "slider.horizontal.3", "SegoeFluent": "E70F", "ThemeIcon": "document-properties"},
    "examples": {"text": "Examples", "description": "The other programs", "SFSymbol": "square.grid.2x2",
                 "SegoeFluent": "E74C", "ThemeIcon": "applications-other"},
    "style_editor": {"text": "Style editor", "description": "Edit the look and try it here",
                     "SFSymbol": "paintbrush", "SegoeFluent": "E790", "ThemeIcon": "preferences-desktop-theme"},
    "table": {"text": "Table", "description": "A table", "SFSymbol": "tablecells", "SegoeFluent": "E80A",
              "ThemeIcon": "x-office-spreadsheet"},
}
MESSAGES = {
    "gallery.hello": {"level": "info", "title": "Hello", "text": "Hello, {name}."},
    "gallery.confirm_delete": {"level": "question", "title": "Delete", "text": "Delete “{name}”?"},
}


#: The other examples: (file, name, what it shows).
EXAMPLES = (
    ("minimal", "Minimal", "The smallest program"),
    ("settings_dialog", "Settings dialog", "A dialog that remembers what was typed, messages and questions"),
    ("background_and_log", "Background and log", "Work on another thread, stopped or failed; the log viewer"),
    ("translated", "Translated", "Actions of its own, in Italian"),
    ("colors_and_fonts", "Colours, fonts and lines", "matplotlib's menus in an inspector"),
)


class Gallery(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        # After setup(): these read the program's constants when they are imported.
        from libreui.styles.icons import mac_look
        from libreui.styles.style import load_icon
        from libreui.utils.screen_fit import fit_on_show
        from libreui.widgets.nav_bar import NavBarItem, NavigationBar

        self.setWindowTitle("LibreUi Gallery")
        self._started: list[QProcess] = []
        self.resize(1120, 720)
        self.navigation = NavigationBar({
            "Controls": {
                "cards": NavBarItem("Cards", load_icon("home"), self._cards(), "Cards, pills, rows"),
                "menus": NavBarItem("Menus", load_icon("menus"), self._menus(), "Menus of lines, markers, colours, fonts"),
                "fields": NavBarItem("Fields", load_icon("fields"), self._fields(), "Numbers, notes, steps, a strip"),
                "editors": NavBarItem("Editors", load_icon("editors"), self._editors(),
                                      "Markers, effects, cycles, a table of properties"),
                "lists": NavBarItem("Lists and tables", load_icon("table"), self._lists(), "A list of objects, a table"),
                "picture": NavBarItem("Pictures", load_icon("preview"), self._picture(), "A picture, a bar that wraps"),
            },
            "Program": {
                "examples": NavBarItem("Examples", load_icon("examples"), self._examples(), "The other programs"),
                "style_editor": NavBarItem("Style editor", load_icon("style_editor"), None,
                                           "Edit the look of the controls and try it on this window"),
                "log": NavBarItem("Log viewer", load_icon("log_viewer"), None, "What was written in the log"),
                "dialog": NavBarItem("Dialog", load_icon("info"), None, "A dialog of titled frames"),
            },
        }, self, panel_margins=(8, 12, 8, 8), mac_rows=mac_look())
        self.navigation.action_clicked.connect(self._on_action)
        split = QSplitter(Qt.Orientation.Horizontal, self)
        split.addWidget(self.navigation)
        split.addWidget(self._inspector())
        split.setSizes([740, 380])
        self.setCentralWidget(split)
        from libreui.logger import applogger

        applogger.set_status_bar(self.statusBar())
        self.navigation.select("cards")
        fit_on_show(self)

    # -- The pages at the left

    def _cards(self) -> QWidget:
        from libreui.styles.style import create_action_button, dress_search_field, load_icon
        from libreui.widgets.capsule import Capsule, pill_button
        from libreui.widgets.nav_bar import NavPanel
        from libreui.widgets.sf_widgets import SFLinkRow, SFShareBar

        page = NavPanel(self)
        page.add_widget(pill_button(page, "Greet", "A message of the catalogue", self._greet, load_icon("greet")))

        box = page.add_frame("Search and bars")
        box.layout().addWidget(dress_search_field(QLineEdit(box), "Search..."))
        capsule = Capsule(box)
        for action in ("up", "down"):
            capsule.add_button(load_icon(action), action.title())
        capsule.add_line()
        capsule.add_button(load_icon("info"), "Info")
        box.layout().addWidget(capsule, 0, Qt.AlignmentFlag.AlignLeft)

        box = page.add_frame("Space")
        self.space = SFShareBar(box)
        self.space.set_share(0.2)
        note = QLabel("20 % could be reclaimed", box)
        note.setProperty("muted", True)
        box.layout().addWidget(self.space)
        box.layout().addWidget(note)

        box = page.add_frame("Buttons")
        row = QHBoxLayout()
        create_action_button(parent=box, action_id="save", action=self._work, layout=row)
        create_action_button(parent=box, action_id="delete", action=self._delete, layout=row)
        row.addStretch(1)
        box.layout().addLayout(row)

        box = page.add_frame("More", margins=(0, 0, 0, 0))
        link = SFLinkRow("Log viewer", load_icon("log_viewer"), box)
        link.set_value("1")
        link.clicked.connect(lambda: self._on_action("log"))
        box.layout().addWidget(link)
        return page

    def _menus(self) -> QWidget:
        """Every kind of drop-down menu: plain, to type in, and matplotlib's with their pictures."""
        from libreui.widgets.nav_bar import NavPanel

        page = NavPanel(self)

        def frame(title: str, rows: list[tuple[str, QWidget]]) -> None:
            form = QFormLayout()
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            for words, menu in rows:
                form.addRow(words, menu)
            page.add_frame(title).layout().addLayout(form)

        plain, typed, off = QComboBox(), QComboBox(), QComboBox()
        typed.setEditable(True)
        off.setEnabled(False)
        for menu in (plain, typed, off):
            menu.addItems(["One", "Two", "Three"])
        plain.insertSeparator(2)
        frame("Menus", [("To choose", plain), ("To type in", typed), ("Not available", off)])
        try:
            from libreui.widgets.color_combo import MatplotlibColorCombo
            from libreui.widgets.color_picker import ColorPickerButton
            from libreui.widgets.colormap_combo import ColormapCombo
            from libreui.widgets.edge_style_combo import CapStyleCombo, JoinStyleCombo
            from libreui.widgets.font_combo import MatplotlibFontCombo
            from libreui.widgets.hatch_combo import HatchStyleCombo
            from libreui.widgets.line_combo import LineStyleCombo
            from libreui.widgets.marker_combo import MarkerStyleCombo
        except ImportError:
            page.add_widget(QLabel("The other menus need matplotlib: pip install matplotlib"))
            return page
        line, marker, colormap = LineStyleCombo(), MarkerStyleCombo(), ColormapCombo()
        line.set_current_linestyle("--")
        marker.set_current_marker("o")
        colormap.set_current_colormap("viridis")
        frame("Lines and markers", [("Line", line), ("Marker", marker), ("Join", JoinStyleCombo()),
                                    ("Cap", CapStyleCombo()), ("Hatch", HatchStyleCombo())])
        frame("Colours and fonts", [("Colour", MatplotlibColorCombo()), ("Any colour", ColorPickerButton()),
                                    ("Colormap", colormap), ("Font", MatplotlibFontCombo(include_none=False))])
        return page

    def _fields(self) -> QWidget:
        """The fields that fit what is written in them, and the ways of stepping through things."""
        from libreui.styles.style import load_icon
        from libreui.widgets.capsule import Capsule
        from libreui.widgets.full_screen_lights import FullScreenLights
        from libreui.widgets.growing_text import GrowingText
        from libreui.widgets.nav_bar import NavPanel
        from libreui.widgets.navigation_strip import NavigationStrip
        from libreui.widgets.number_box import NumberBox
        from libreui.widgets.pick_list import PickList
        from libreui.widgets.stepper import Stepper

        page = NavPanel(self)
        box = page.add_frame("Numbers and notes")
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow("Any number", NumberBox(box, 2.5e-6))
        self.notes = GrowingText(box, least=2, most=8)
        self.notes.setPlaceholderText("Taller as you write")
        form.addRow("Notes", self.notes)

        def fill(pick: PickList) -> None:
            pick.add_header("Greetings")
            pick.add("Hello", "Hello! ", "Written in the notes")
            pick.add("Good evening", "Good evening! ")
            pick.add_separator()
            pick.add("Clear", self.notes.clear, "Runs something instead")

        self.pick = PickList(box, "Insert", "What is chosen goes in the notes", fill)
        self.pick.picked.connect(self.notes.insertPlainText)
        form.addRow("A list that is a menu", self.pick)
        box.layout().addLayout(form)

        box = page.add_frame("One after the other")
        row = QHBoxLayout()
        self.stepper, place = Stepper(box, previous_tip="Previous page", next_tip="Next page"), QLabel(box)
        self._place = 0

        def step(by: int) -> None:
            self._place += by
            self.stepper.set_position(self._place, 5)
            place.setText(f"{self._place + 1} / 5")

        self.stepper.step.connect(step)
        step(0)
        row.addWidget(self.stepper)
        row.addWidget(place)
        row.addStretch(1)
        box.layout().addLayout(row)

        box = page.add_frame("A bar that scrolls")
        pill = Capsule(box)
        for action in ("new", "open", "save", "copy", "paste", "undo", "edit", "rename", "delete", "reload", "run",
                       "info", "settings"):
            pill.add_button(load_icon(action), action.title())
        holder = QWidget(box)
        holder.setMaximumWidth(280)
        inside = QHBoxLayout(holder)
        inside.setContentsMargins(0, 0, 0, 0)
        inside.addWidget(NavigationStrip(pill, holder))
        box.layout().addWidget(holder)

        box = page.add_frame("The lights of a full screen")
        lights = FullScreenLights(box, self.close, self.showNormal)
        box.layout().addWidget(lights)
        lights.show()
        return page

    def _editors(self) -> QWidget:
        """What matplotlib draws, edited: a marker, an effect, the property cycle, a table of properties."""
        from libreui.widgets.nav_bar import NavPanel

        page = NavPanel(self)
        try:
            from libreui.utils import markers
            from libreui.widgets.cycler_button import CyclerButton
            from libreui.widgets.dictionary_editor import DictEditorPanel
            from libreui.widgets.marker_combo import MarkerStyleCombo
            from libreui.widgets.path_effect_combo import PathEffectCombo
            from libreui.widgets.style_chooser import SYMBOLS, StyleChooser
        except ImportError:
            page.add_widget(QLabel("The editors need matplotlib: pip install matplotlib"))
            return page
        box = page.add_frame("A marker, chosen or drawn")
        combo = MarkerStyleCombo()
        self.chooser = StyleChooser(combo, is_custom=markers.is_custom, select=combo.set_current_marker,
                                    hint="e.g. ★  or  (5, 1, 0)", symbols=SYMBOLS, shapes=True, paths=True, parent=box)
        combo.set_current_marker("(5, 1, 0)")
        self.chooser.sync()
        box.layout().addWidget(self.chooser)

        box = page.add_frame("An effect, a cycle")
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.effect, self.cycle = PathEffectCombo(box), CyclerButton(box)
        self.effect.set_current_effect("shadow + glow(8, gold)")
        self.cycle.set_cycle_text("cycler('color', ['0072B2', 'D55E00', '009E73', 'CC79A7'])")
        form.addRow("Effect", self.effect)
        form.addRow("Cycle", self.cycle)
        box.layout().addLayout(form)

        self.properties = DictEditorPanel({
            "color": {"default": "#0072B2", "group": "Line"}, "linestyle": {"default": "--", "group": "Line"},
            "linewidth": {"default": 1.5, "group": "Line"}, "marker": {"default": "o", "group": "Marker"},
            "markersize": {"default": 6.0, "group": "Marker"}, "cmap": {"default": "viridis", "group": "Fill"},
            "hatch": {"default": "//", "group": "Fill"}, "visible": {"default": True, "group": "Fill"},
        }, page)
        self.properties.tree.expandAll()
        page.add_frame("A dictionary as a table", self.properties)
        return page

    def _examples(self) -> QWidget:
        from libreui.styles.style import load_icon
        from libreui.widgets.nav_bar import NavPanel
        from libreui.widgets.tool_card import CARD_PICTURE, ToolCard

        page = NavPanel(self)
        for name, title, hint in EXAMPLES:
            card = ToolCard(load_icon("run").pixmap(CARD_PICTURE, CARD_PICTURE), title, hint, page)
            card.clicked.connect(lambda _checked=False, name=name: self.start_example(name))
            page.add_widget(card)
        return page

    def start_example(self, name: str) -> QProcess:
        """Start another example as the program it is; those still open end with this window."""
        from libreui.logger import applogger

        process = QProcess(self)
        process.errorOccurred.connect(lambda _error: applogger.error("%s: %s", name, process.errorString()))
        process.finished.connect(lambda code, _status: applogger.error("%s ended with an error", name) if code else None)
        self._started.append(process)
        process.start(sys.executable, [str(Path(__file__).resolve().parent / f"{name}.py")])
        return process

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        editor = self.findChild(QDialog, "styleEditor")
        if editor is not None and editor.isVisible() and not editor.close():
            event.ignore()
            return
        for process in self._started:
            process.blockSignals(True)
            if process.state() != QProcess.ProcessState.NotRunning:
                process.terminate()
                if not process.waitForFinished(1000):
                    process.kill()
                    process.waitForFinished(1000)
        super().closeEvent(event)

    def open_style_editor(self) -> QDialog:
        """The editor beside this window, which stays in use: what Apply changes is seen on every page."""
        from libreui.dialogs.style_editor import StyleEditorDialog

        editor = self.findChild(QDialog, "styleEditor")
        if editor is None:
            editor = StyleEditorDialog(self)
            editor.setObjectName("styleEditor")
        editor.show()
        editor.raise_()
        return editor

    def _lists(self) -> QWidget:
        from libreui.styles.style import load_icon
        from libreui.widgets.nav_bar import NavPanel
        from libreui.widgets.object_list import ObjectKind, ObjectList
        from libreui.widgets.sf_widgets import mark_banded

        page = NavPanel(self)
        kinds = [ObjectKind("note", load_icon("edit"), "Add a note"), ObjectKind("table", load_icon("table"), "Add a table")]
        self.objects = ObjectList(kinds, page, name="Objects")
        self._made = [("note", 0), ("table", 0)]
        self.objects.add_requested.connect(self._add_object)
        self.objects.delete_requested.connect(self._delete_objects)
        self._show_objects()
        page.add_frame("Objects", self.objects)

        table = QTableWidget(6, 3, page)
        table.setHorizontalHeaderLabels(["Name", "Width", "Height"])
        for row in range(6):
            for column, text in enumerate((f"Item {row + 1}", str(row * 3 + 4), str(row * 2 + 1))):
                table.setItem(row, column, QTableWidgetItem(text))
        table.verticalHeader().hide()
        table.setMinimumHeight(230)
        mark_banded(table)
        page.add_frame("Table", table, margins=(0, 0, 0, 0))
        return page

    def _picture(self) -> QWidget:
        from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter

        from libreui.styles.style import load_icon
        from libreui.widgets.button_track import ButtonTrack
        from libreui.widgets.image_view import Histogram, ImageMark, ImageView
        from libreui.widgets.nav_bar import NavPanel
        from libreui.widgets.pill_bar import MoreMenu, PillBar, PillBarArea, SortButton
        from libreui.widgets.search_field import FilterSearchField
        from libreui.widgets.tool_card import CARD_PICTURE, StepBar, ToolCard

        page = NavPanel(self)
        bar = PillBar()
        SortButton([(0, "Name"), (1, "Date")], bar)
        bar.separator()
        for action in ("open", "save", "copy"):
            bar.button(action, action.title(), lambda: None)
        bar.separator()
        more = MoreMenu(bar, "More commands")
        more.button("info", "Information", self._greet)
        bar.add(more.button_widget)
        box = page.add_frame("A bar that wraps, a search, a track")
        box.layout().addWidget(PillBarArea(bar, box))
        search = FilterSearchField("Search...", "Clear search and filters", box)
        search.cleared.connect(search.clear)
        box.layout().addWidget(search)
        track = ButtonTrack(parent=box)
        for words in ("Table", "Mosaic", "Single"):
            track.add(QPushButton(words), 1)
        track.group.buttons()[0].setChecked(True)
        box.layout().addWidget(track)

        image = QImage(640, 360, QImage.Format.Format_RGB32)
        painter = QPainter(image)
        sky = QLinearGradient(0, 0, 0, 360)
        for place, colour in ((0, "#2f6fe4"), (0.6, "#ffd9a0"), (0.61, "#3c7f55"), (1, "#1f3f2b")):
            sky.setColorAt(place, QColor(colour))
        painter.fillRect(image.rect(), sky)
        painter.end()
        box = page.add_frame("Picture")
        view = ImageView(box)
        view.setMinimumHeight(190)
        view.set_image(image)
        view.set_marks([ImageMark("horizon", (0.35, 0.5, 0.3, 0.2), "Horizon", "Click")])
        histogram = Histogram(box)
        counts = [[0] * 256 for _channel in range(3)]
        for y in range(image.height()):
            colour = image.pixelColor(0, y)
            for channel, level in zip(counts, (colour.red(), colour.green(), colour.blue())):
                channel[level] += image.width()
        histogram.set_counts(counts)
        box.layout().addWidget(view)
        box.layout().addWidget(histogram)

        box = page.add_frame("Commands as cards")
        steps = StepBar(4, box)
        steps.set_current(1, "#B9822E")
        box.layout().addWidget(steps)
        side = CARD_PICTURE
        for action, words, hint, look in (("run", "Enhance", "Light and colours, in one click", "lead"),
                                          ("delete", "Clean up", "Takes the marked ones away", "danger")):
            card = ToolCard(load_icon(action).pixmap(side, side), words, hint, box)
            card.setProperty(look, True)
            box.layout().addWidget(card)
        return page

    def _show_objects(self) -> None:
        self.objects.set_objects([(key, f"{key[0].title()} {key[1] + 1}", "") for key in self._made])

    def _add_object(self, kind: str) -> None:
        self._made.append((kind, 1 + max((place for other, place in self._made if other == kind), default=-1)))
        self._show_objects()
        self.objects.select([self._made[-1]])

    def _delete_objects(self) -> None:
        chosen = self.objects.selected()
        self._made = [key for key in self._made if key not in chosen]
        self._show_objects()

    # -- The inspector at the right

    def _inspector(self) -> QWidget:
        from libreui import config
        from libreui.styles.themes import APP_APPEARANCES, available_app_styles
        from libreui.widgets.inspector import InspectorCard, InspectorForm, InspectorPages
        from libreui.widgets.sf_widgets import PanelCheck, PanelCombo

        def page(*sections: InspectorCard) -> QScrollArea:
            body = QWidget()
            column = QVBoxLayout(body)
            for section in sections:
                column.addWidget(section)
            column.addStretch(1)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setWidget(body)
            body.setProperty("inspectorPage", True)
            return scroll

        look = InspectorCard(None, "Look", "gallery.look")
        form = InspectorForm(look.card)
        self.appearance, self.style_choice = PanelCombo(form), PanelCombo(form)
        for key, label in APP_APPEARANCES:
            self.appearance.addItem(label, key)
        for key, label in available_app_styles():
            self.style_choice.addItem(label, key)
        self.appearance.setCurrentIndex(self.appearance.findData(config.get_value("app_appearance", "system")))
        self.style_choice.setCurrentIndex(self.style_choice.findData(config.get_value("app_style", "automatic")))
        app = QApplication.instance()
        self.appearance.activated.connect(lambda: libreui.set_appearance(app, self.appearance.currentData()))
        self.style_choice.activated.connect(lambda: libreui.set_appearance(app, style=self.style_choice.currentData()))
        form.add_row("Appearance", self.appearance)
        form.add_row("Style", self.style_choice)
        look.card.layout().addWidget(form)

        size = InspectorCard(None, "Size", "gallery.size")
        form = InspectorForm(size.card)
        for label, value in (("Width", 640), ("Height", 480)):
            spin = QSpinBox(form)
            spin.setRange(1, 9999)
            spin.setValue(value)
            form.add_row(label, spin)
        form.add_row("Keep the proportions", PanelCheck(form))
        size.card.layout().addWidget(form)

        text = InspectorCard(None, "Text", "gallery.text")
        form = InspectorForm(text.card)
        form.add_row("Title", QLineEdit("Untitled", form))
        form.add_row("Bold", QCheckBox(form))
        text.card.layout().addWidget(form)

        pages = InspectorPages(self)
        pages.setProperty("inspectorPage", True)
        pages.addTab(page(look, size), "General")
        pages.addTab(page(text), "Text")
        return pages

    # -- What the program does

    def _on_action(self, key: str) -> None:
        if key == "log":
            from libreui.dialogs.log_viewer import LogViewerDialog

            LogViewerDialog(self).exec()
        elif key == "style_editor":
            self.open_style_editor()
        elif key == "dialog":
            self.settings_dialog().exec()

    def settings_dialog(self) -> QWidget:
        from libreui.dialogs.panel_dialog import SettingsTableDialog

        dialog = SettingsTableDialog(self, title="A dialog", settings_title="Settings", content_title="Content",
                                     settings_width=260)
        dialog.settings_layout.addWidget(QCheckBox("An option", dialog))
        dialog.settings_layout.addWidget(QPushButton("A button", dialog))
        dialog.settings_layout.addStretch(1)
        dialog.content_layout.addWidget(QLabel("What the settings change.", dialog))
        dialog.content_layout.addStretch(1)
        dialog.add_action("close", dialog.reject)
        dialog.add_action("apply", dialog.accept, default=True)
        return dialog

    def _greet(self) -> None:
        from libreui.utils.messages import show_message

        show_message(self, "gallery.hello", name="world")

    def _delete(self) -> None:
        from libreui.logger import applogger
        from libreui.utils.messages import ask

        if ask(self, "gallery.confirm_delete", name="Item 1"):
            applogger.warning("Item 1 was deleted")

    def _work(self) -> None:
        """A second of work on another thread: the window stays alive."""
        from libreui.logger import applogger
        from libreui.utils.background import run_in_background

        applogger.info("Saving...")
        self._task = run_in_background(lambda _cancel: time.sleep(1.0), self._saved,
                                       lambda error: applogger.error("Not saved: %s", error))

    def _saved(self, _result: object) -> None:
        from libreui.logger import applogger

        applogger.info("Saved")


def main() -> int:
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--style", default=None)
    options.add_argument("--appearance", default="system", choices=("light", "dark", "system"))
    options.add_argument("--shot", default=None, help="draw the window to this file and end")
    options.add_argument("--page", default="cards")
    chosen = options.parse_args()

    app = QApplication(sys.argv[:1])
    with tempfile.TemporaryDirectory() as folder:
        libreui.setup(app, "libreui-gallery", actions=ACTIONS, messages=MESSAGES, appearance=chosen.appearance,
                      settings_file=Path(folder) / "settings.json", log_dir=Path(folder) / "logs")
        if chosen.style:
            libreui.set_appearance(app, style=chosen.style)
        window = Gallery()
        window.navigation.select(chosen.page)
        if chosen.shot:
            window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        window.show()
        if chosen.shot:
            for _ in range(20):
                app.processEvents()
                time.sleep(0.02)
            window.grab().save(chosen.shot)
            window.close()
            result = 0
        else:
            result = app.exec()
        from libreui.logger import AppLogger

        AppLogger.reset()  # lets go of the log, so that Windows can delete the folder
    return result


if __name__ == "__main__":
    raise SystemExit(main())
