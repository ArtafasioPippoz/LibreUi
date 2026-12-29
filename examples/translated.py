"""The program's own actions, in Italian: any function from text to text translates (gettext's, or a dictionary's)."""
from __future__ import annotations

import _start
from PySide6.QtWidgets import QHBoxLayout, QMainWindow

ACTIONS = {
    "water": {"text": "Water", "description": "Water the plants", "SFSymbol": "drop", "SegoeFluent": "EB42",
              "ThemeIcon": "weather-showers"},
}
ITALIAN = {"Water": "Annaffia", "Water the plants": "Annaffia le piante", "Save": "Salva", "Delete": "Elimina",
           "Watered {count} times": "Annaffiate {count} volte"}


def italian(text: str) -> str:
    return ITALIAN.get(text, text)


def make_window() -> QMainWindow:
    from libreui.i18n import _
    from libreui.styles.style import create_action_button
    from libreui.widgets.nav_bar import NavPanel

    window = QMainWindow()
    window.resize(420, 180)
    window.times = 0

    def water() -> None:
        window.times += 1
        window.statusBar().showMessage(_("Watered {count} times").format(count=window.times))

    page = NavPanel(window)
    page.setContentsMargins(12, 12, 12, 12)
    box = page.add_frame("Giardino")
    row = QHBoxLayout()
    window.buttons = [create_action_button(parent=box, action_id=action, action=water, layout=row)
                      for action in ("water", "save", "delete")]
    row.addStretch(1)
    box.layout().addLayout(row)
    window.setCentralWidget(page)
    return window


if __name__ == "__main__":
    raise SystemExit(_start.run("libreui-translated", make_window, actions=ACTIONS, translate=italian))
