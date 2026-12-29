"""A dialog that remembers what was typed in it, and messages from the catalogue."""
from __future__ import annotations

import _start
from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel, QLineEdit, QMainWindow, QSpinBox

MESSAGES = {
    "example.no_name": {"level": "warning", "title": "Name", "text": "Give the export a name."},
    "example.done": {"level": "info", "title": "Export", "text": "“{name}” exported, {copies} copies."},
    "example.forget": {"level": "question", "title": "Export", "text": "Forget what was typed?"},
}
STATE = "example_export"


def make_dialog(parent=None):
    from libreui.dialogs.panel_dialog import SettingsTableDialog
    from libreui.utils.dialog_state import restore_dialog_state, save_dialog_state
    from libreui.utils.messages import ask, show_message
    from libreui.widgets.inspector import InspectorForm

    class ExportDialog(SettingsTableDialog):
        def __init__(self) -> None:
            super().__init__(parent, title="Export", settings_title="Settings", content_title="Summary",
                             settings_width=320)
            # Kept by attribute name: name, kind, copies, open_after.
            self.name = QLineEdit(self)
            self.kind = QComboBox(self)
            self.kind.addItems(["PDF", "PNG", "SVG"])
            self.copies = QSpinBox(self)
            self.copies.setRange(1, 99)
            self.open_after = QCheckBox(self)
            form = InspectorForm(self)
            for label, control in (("Name", self.name), ("Format", self.kind), ("Copies", self.copies),
                                   ("Open it afterwards", self.open_after)):
                form.add_row(label, control)
            self.settings_layout.addWidget(form)
            self.settings_layout.addStretch(1)
            self.summary = QLabel(self)
            self.summary.setWordWrap(True)
            self.content_layout.addWidget(self.summary)
            self.content_layout.addStretch(1)
            self.add_action("clear", self.forget, left=True)
            self.add_action("close", self.reject)
            self.add_action("apply", self.export, default=True)
            restore_dialog_state(self, STATE)
            self.name.textChanged.connect(self._summarize)
            self.kind.currentTextChanged.connect(self._summarize)
            self.copies.valueChanged.connect(self._summarize)
            self._summarize()

        def _summarize(self) -> None:
            self.summary.setText(f"{self.name.text() or '—'}.{self.kind.currentText().lower()} × {self.copies.value()}")

        def export(self) -> None:
            if not self.name.text().strip():
                show_message(self, "example.no_name")
                return
            save_dialog_state(self, STATE)
            show_message(self, "example.done", name=self.name.text(), copies=self.copies.value())
            self.accept()

        def forget(self) -> None:
            from libreui.utils.dialog_state import clear_state

            if ask(self, "example.forget"):
                clear_state(STATE)
                self.name.clear()
                self.kind.setCurrentIndex(0)
                self.copies.setValue(1)
                self.open_after.setChecked(False)

    return ExportDialog()


def make_window() -> QMainWindow:
    from libreui.widgets.capsule import pill_button
    from libreui.widgets.nav_bar import NavPanel

    window = QMainWindow()
    window.setWindowTitle("Settings dialog")
    window.resize(400, 200)
    page = NavPanel(window)
    page.setContentsMargins(12, 12, 12, 12)
    page.add_widget(pill_button(page, "Export...", "Open it twice: it remembers", lambda: make_dialog(window).exec()))
    window.setCentralWidget(page)
    return window


if __name__ == "__main__":
    raise SystemExit(_start.run("libreui-settings", make_window, messages=MESSAGES))
