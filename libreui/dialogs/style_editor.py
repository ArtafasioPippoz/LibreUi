"""The style editor: one of libreui/styles/*.qss, edited and tried live on the program's own windows.

Apply dresses the whole application in the edited sheet as ``apply_platform_style`` would with the saved one; closing
puts the saved style back. Save writes the file and keeps the previous one beside it as .qss.bak. It is a tool for who
works on the look: show it without blocking (``StyleEditorDialog(window).show()``) and use the program meanwhile.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontDatabase, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import libreui
from libreui.dialogs.card_dialog import CardDialog
from libreui.i18n import _
from libreui.styles import themes
from libreui.styles.palettes import PALETTES
from libreui.styles.style import TitledCard, load_icon
from libreui.widgets.capsule import Capsule

STYLES_DIR = Path(themes.__file__).resolve().parent
_TOKEN = re.compile(r"@([A-Z][A-Z0-9_]*)@")


class StyleEditorDialog(CardDialog):
    """Pick a style, edit its sheet, Apply to see it, Save to keep it."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, _("Style editor"), QSize(1100, 680))
        self._path: Path | None = None
        self._applied = False
        #: Each sheet's text as it is being edited: going to another style and back loses nothing.
        self._texts: dict[Path, str] = {}

        top = QHBoxLayout()
        self.style_choice = QComboBox(self)
        for key, label in themes.available_app_styles():
            if key in themes.APP_STYLE_QSS:
                self.style_choice.addItem(label, key)
        style = themes.resolve_app_style()
        if style == themes.APP_STYLE_AUTOMATIC:
            style = str(themes._automatic_qss_name()).removesuffix(".qss")
        # On Linux the macOS sheet is the Linux style, listed as that alone.
        if self.style_choice.findData(style) < 0:
            style = "linux"
        self.style_choice.setCurrentIndex(self.style_choice.findData(style))
        self.appearance = QComboBox(self)
        self.appearance.addItem(_("Light"), "light")
        self.appearance.addItem(_("Dark"), "dark")
        dark = QApplication.palette().window().color().lightness() < 128
        self.appearance.setCurrentIndex(int(dark))
        self._find = QLineEdit(self)
        self._find.setPlaceholderText(_("Find (Return: next)"))
        self._find.returnPressed.connect(self._find_next)
        for words, widget in ((_("Style"), self.style_choice), (_("Appearance"), self.appearance)):
            top.addWidget(QLabel(words, self))
            top.addWidget(widget)
        top.addWidget(self._find, 1)

        self.editor = QPlainTextEdit(self)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(11)
        self.editor.setFont(font)
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.tokens = QListWidget(self)
        self.tokens.setToolTip(_("The palette's tokens this sheet uses, with their values."))

        split = QSplitter(Qt.Orientation.Horizontal, self)
        left = QSplitter(Qt.Orientation.Vertical, split)
        left.addWidget(self.editor)
        left.addWidget(self.tokens)
        left.setSizes([520, 140])
        split.addWidget(left)
        split.addWidget(self._sample())
        split.setSizes([620, 380])
        self.body.addLayout(top)
        self.body.addWidget(split, 1)

        self._note = QLabel("", self)
        self._note.setProperty("muted", True)
        self.add_left(self._note)
        self.add_button(_("Restore the saved style"), self.restore)
        self.add_button(_("Apply"), self.apply)
        self.add_button(_("Save"), self.save, primary=True).setDefault(False)  # Return finds the next, in the field

        self.editor.textChanged.connect(self._list_tokens)
        self.appearance.currentIndexChanged.connect(self._list_tokens)
        self.style_choice.currentIndexChanged.connect(self._load)
        self._load()

    def _sample(self) -> QWidget:
        """The commonest controls, for a program that shows few of them."""
        page = QWidget(self)
        page.setProperty("toolboxPage", True)
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        column = QVBoxLayout(page)
        card = TitledCard(page, _("A titled card"))
        inner = card.card.layout()
        row = QHBoxLayout()
        row.addWidget(QPushButton(_("Button"), card.card))
        combo = QComboBox(card.card)
        combo.addItems([_("Menu"), _("Second")])
        row.addWidget(combo)
        row.addWidget(QSpinBox(card.card))
        inner.addLayout(row)
        inner.addWidget(QCheckBox(_("Check box"), card.card))
        inner.addWidget(QLineEdit(_("A line of text"), card.card))
        muted = QLabel(_("A muted sentence under a control."), card.card)
        muted.setProperty("muted", True)
        inner.addWidget(muted)
        column.addWidget(card)
        capsule = Capsule(page)
        for action in ("up", "down", "copy", "delete"):
            capsule.add_button(load_icon(action), action.title())
        column.addWidget(capsule, 0, Qt.AlignmentFlag.AlignLeft)
        table = QTableWidget(4, 3, page)
        table.setHorizontalHeaderLabels(["x", "y", "group"])
        for line in range(4):
            for place, value in enumerate((line, line * line, "ab"[line % 2])):
                table.setItem(line, place, QTableWidgetItem(str(value)))
        column.addWidget(table, 1)
        return page

    # ------------------------------------------------------------------
    def _load(self) -> None:
        """Show the sheet of the style chosen (macOS and Linux share one)."""
        name = themes.APP_STYLE_QSS[str(self.style_choice.currentData())][0]
        path = STYLES_DIR / str(name)
        if path != self._path:
            if self._path is not None:
                self._texts[self._path] = self.editor.toPlainText()
            self._path = path
            self.editor.setPlainText(self._texts.get(path) or path.read_text(encoding="utf-8"))
        self._list_tokens()
        self._say(_("{name}: {count} lines.").format(name=path.name, count=self.editor.blockCount()))

    def _say(self, words: str) -> None:
        self._note.setText(words)

    def _palette_key(self) -> str:
        yaru = "yaru_" if self.style_choice.currentData() == "linux" else ""
        return yaru + str(self.appearance.currentData())

    def _list_tokens(self) -> None:
        values = PALETTES[self._palette_key()].tokens()
        self.tokens.clear()
        for name in sorted(set(_TOKEN.findall(self.editor.toPlainText()))):
            if name in values:
                self.tokens.addItem(f"@{name}@  =  {values[name]}")

    def _find_next(self) -> None:
        if not self.editor.find(self._find.text()):
            self.editor.moveCursor(QTextCursor.MoveOperation.Start)
            self.editor.find(self._find.text())

    def unsaved(self) -> list[Path]:
        """The sheets whose text is not the file's."""
        texts = dict(self._texts)
        if self._path is not None:
            texts[self._path] = self.editor.toPlainText()
        return [path for path, text in texts.items() if text != path.read_text(encoding="utf-8")]

    # ------------------------------------------------------------------
    def apply(self) -> None:
        """Dress the application in the text as it is; nothing is saved."""
        themes.apply_platform_style(QApplication.instance(), str(self.style_choice.currentData()),
                                    str(self.appearance.currentData()), sheet=self.editor.toPlainText())
        self._applied = True
        self._say(_("Applied to every window, not saved."))

    def restore(self) -> None:
        """The program's own style again, from the files."""
        libreui._apply(QApplication.instance())
        self._applied = False
        self._say(_("The saved style again."))

    def save(self) -> None:
        if self._path is None:
            return
        try:
            shutil.copy2(self._path, self._path.with_suffix(".qss.bak"))
            self._path.write_text(self.editor.toPlainText(), encoding="utf-8")
        except OSError as error:  # a package installed where the user cannot write
            self._say(_("Not saved: {error}").format(error=error))
            return
        self._say(_("Saved {name}; the one before is {name}.bak.").format(name=self._path.name))

    def done(self, result: int) -> None:
        unsaved = self.unsaved()
        if unsaved:
            box = QMessageBox(QMessageBox.Icon.Question, _("Style editor"),
                              _("Close without saving {names}?").format(names=", ".join(p.name for p in unsaved)),
                              QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
            if box.exec() != QMessageBox.StandardButton.Yes:
                return
        if self._applied:
            self.restore()
        super().done(result)
