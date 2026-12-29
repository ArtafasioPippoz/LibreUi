"""Every control of libreui in one small program: a starting point for yours.

    python examples/gallery.py [--style fluent_win11] [--appearance dark] [--shot picture.png]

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

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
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
    "table": {"text": "Table", "description": "A table", "SFSymbol": "tablecells", "SegoeFluent": "E80A",
              "ThemeIcon": "x-office-spreadsheet"},
}
MESSAGES = {
    "gallery.hello": {"level": "info", "title": "Hello", "text": "Hello, {name}."},
    "gallery.confirm_delete": {"level": "question", "title": "Delete", "text": "Delete “{name}”?"},
}


class Gallery(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        # After setup(): these read the program's constants when they are imported.
        from libreui.styles.icons import mac_look
        from libreui.styles.style import load_icon
        from libreui.utils.screen_fit import fit_on_show
        from libreui.widgets.nav_bar import NavBarItem, NavigationBar

        self.setWindowTitle("libreui")
        self.resize(1120, 720)
        self.navigation = NavigationBar({
            "Controls": {
                "cards": NavBarItem("Cards", load_icon("home"), self._cards(), "Cards, pills, rows"),
                "lists": NavBarItem("Lists and tables", load_icon("table"), self._lists(), "A list of objects, a table"),
                "picture": NavBarItem("Pictures", load_icon("preview"), self._picture(), "A picture, a bar that wraps"),
            },
            "Program": {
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
