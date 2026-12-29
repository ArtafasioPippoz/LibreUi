"""Application styles: the QSS themes, their palettes, and applying one."""
from __future__ import annotations

import contextlib
import gc
import platform
import re
from collections.abc import Iterator
from pathlib import Path

from PySide6 import QtGui, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from libreui.logger import applogger
from libreui.styles.controls import CONTROLS_QSS
from libreui.styles.palettes import themed_qss
from libreui.styles import icons as _icons
from libreui.styles.icons import _substitute_qss_symbols, substitute_ui_font
from libreui.styles.metrics import _STYLES_DIR, PlatformStyle
from libreui.config import get_value


# Styles
# ----------------------------------------------------------------------
def _load_qss(name: str) -> tuple[str | None, Path | None]:
    """Load a QSS file by name from the app styles directory."""
    return _read_qss_path(_STYLES_DIR / name)


def _read_qss_path(path: Path) -> tuple[str | None, Path | None]:
    """Load a QSS file by path, from anywhere on disk.

    A sheet that has gone missing or cannot be read leaves the application
    on no sheet at all rather than raising, which is the same answer
    :func:`_load_qss` has always given.
    """
    if not path.exists():
        applogger.warning("QSS not found: %s", path)
        return None, None

    try:
        return path.read_text(encoding="utf-8"), path
    except (OSError, UnicodeDecodeError):
        applogger.exception("Failed to read QSS: %s", path)
        return None, None


#: What the user can choose between, and what each choice does.
#:
#: A *theme* is one of this application's stylesheets (the .qss files in
#: libreui/styles) plus a palette; "Automatic" picks the one for this desktop.
APP_STYLE_AUTOMATIC: str = "automatic"

#: theme key -> (stylesheet file, palette key). Light or dark is a choice of its own, for every sheet
#: (CONFIG_APP_APPEARANCE): the sheets carry no opaque surface colours worth speaking of, so a dark copy of each
#: would differ from it only in tokens.
APP_STYLE_QSS: dict[str, tuple[str, str]] = {
    "fluent_win11": ("fluent_win11.qss", "light"),
    "macos_native": ("macos_native.qss", "light"),
    # The macOS sheet with GNOME's controls in Ubuntu's colours (_yaru_sheet): Linux's own, and to be tried anywhere.
    "linux": ("macos_native.qss", "light"),
}

# Any other sheet dropped into libreui/styles/ is a theme too, on the light
# palette: the Settings dropdown lists the .qss files shipped here and
# "Automatic", nothing else.
_NAMED_SHEETS = {name for name, _palette in APP_STYLE_QSS.values()}
for _sheet in sorted(_STYLES_DIR.glob("*.qss")):
    if _sheet.name not in _NAMED_SHEETS:
        APP_STYLE_QSS[_sheet.stem] = (_sheet.name, "light")

CONFIG_APP_STYLE: str = "app_style"

#: Labels for the themes; a sheet without one is shown by its file name.
APP_STYLE_LABELS: dict[str, str] = {
    APP_STYLE_AUTOMATIC: "Automatic",
    "fluent_win11": "Windows 11",
    "macos_native": "macOS",
    "linux": "Linux",
}
for _key in APP_STYLE_QSS:
    APP_STYLE_LABELS.setdefault(_key, _key.replace("_", " ").title())


def available_app_styles() -> list[tuple[str, str]]:
    """Return every selectable style as (stored key, label to show):
    Automatic, then each stylesheet shipped in libreui/styles."""
    # On Linux the macOS sheet is the Linux style whatever it is called: one entry there, not two of the same look.
    linux = _is_linux_desktop(platform.system().lower())
    return [(key, label) for key, label in APP_STYLE_LABELS.items() if not (linux and key == "macos_native")]


def _automatic_qss_name() -> str | None:
    """Return the stylesheet this desktop would pick for itself."""
    system = platform.system().lower()
    if system.startswith("win"):
        return "fluent_win11.qss"
    # Linux too: the macOS sheet, in Ubuntu's colours (_yaru_sheet).
    return "macos_native.qss"


def _is_linux_desktop(system: str) -> bool:
    """Neither macOS nor Windows: Linux and the other free desktops, which wear Ubuntu's colours."""
    return system != "darwin" and not system.startswith("win")


#: The macOS sheet's red, AppKit's systemRed and its hover and pressed shades -> Yaru's red and its shades.
_YARU_REDS = {"#FF3B30": "#C7162B", "#E0342A": "#B31427", "#C52E25": "#9E1222"}

#: Ubuntu's own controls (Yaru's, as GTK draws them) where the macOS sheet leaves them to Cocoa or draws them as
#: macOS does: a light face with a thin warm edge and small corners; fields white with the same edge, the accent's
#: when typing; minus and plus in cells of their own; a filled triangle on a pop-up; tabs square, the chosen one
#: underlined in the accent; sidebars with the chosen row the accent from edge to edge; the button that does the
#: job green. Two parts, because a later rule of the same weight wins: the plain push button goes right after the
#: sheet's own plain-button rule, so the coloured, icon-only and guided buttons further down keep beating it,
#: hover included; the rest goes at the end, over the sheet's macOS fields, pop-up buttons, tabs and sidebars.
_UBUNTU_BUTTONS = """
QPushButton {
  background: palette(button);
  color: palette(button-text);
  border: 1px solid @EDGE@;
  border-radius: 4px;
  padding: 4px 12px;
  min-height: 18px;
  font-weight: normal;
}
QPushButton:hover {
  background: @FACE_HOVER@;
}
QPushButton:pressed, QPushButton:checked {
  background: @FACE_PRESSED@;
}
QPushButton:disabled {
  color: palette(mid);
  border-color: rgba(@SHADOW_RGB@, 0.10);
}
QPushButton:flat {
  background: transparent;
  border-color: transparent;
}
QPushButton:flat:hover {
  background: rgba(@SHADOW_RGB@, 0.06);
}
"""

_UBUNTU_CONTROLS = """
QPushButton[primary="true"], QPushButton[accent="true"], QPushButton#primaryDialogButton {
  background: @SUGGESTED@;
  color: #ffffff;
  border: 1px solid @SUGGESTED_PRESSED@;
  border-radius: 4px;
  font-weight: normal;
}
QPushButton[primary="true"]:hover, QPushButton[accent="true"]:hover, QPushButton#primaryDialogButton:hover {
  background: @SUGGESTED_HOVER@;
}
QPushButton[primary="true"]:pressed, QPushButton[accent="true"]:pressed,
QPushButton#primaryDialogButton:pressed {
  background: @SUGGESTED_PRESSED@;
}
QPushButton[primary="true"]:disabled, QPushButton[accent="true"]:disabled,
QPushButton#primaryDialogButton:disabled {
  background: rgba(@SHADOW_RGB@, 0.08);
  color: palette(mid);
  border-color: rgba(@SHADOW_RGB@, 0.10);
}
QPushButton[destructive="true"] {
  border-radius: 4px;
  font-weight: normal;
}
QLineEdit, QAbstractSpinBox, QComboBox:editable {
  background: palette(base);
  color: palette(text);
  border: 1px solid @EDGE@;
  border-radius: 4px;
  padding: 3px 6px;
  min-height: 20px;
}
QLineEdit:focus, QAbstractSpinBox:focus, QComboBox:editable:focus {
  border: 1px solid palette(highlight);
}
QLineEdit:disabled, QAbstractSpinBox:disabled {
  background: palette(window);
  color: palette(mid);
}
QAbstractSpinBox {
  padding-right: 66px;
}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
  background: transparent;
  border: none;
  border-left: 1px solid @EDGE@;
  border-radius: 0px;
  width: 32px;
  height: 22px;
  subcontrol-origin: border;
  subcontrol-position: center right;
  top: 0px;
  bottom: 0px;
}
QAbstractSpinBox::up-button {
  right: 1px;
}
QAbstractSpinBox::down-button {
  right: 34px;
}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {
  background: rgba(@SHADOW_RGB@, 0.06);
}
QAbstractSpinBox::up-button:pressed, QAbstractSpinBox::down-button:pressed {
  background: rgba(@SHADOW_RGB@, 0.14);
}
QAbstractSpinBox::up-arrow, QAbstractSpinBox::down-arrow {
  width: 10px;
  height: 10px;
  top: 0px;
  bottom: 0px;
}
QAbstractSpinBox::up-arrow {
  image: url(@ICON:spin_plus@);
}
QAbstractSpinBox::down-arrow {
  image: url(@ICON:spin_minus@);
}
QComboBox {
  background: palette(button);
  color: palette(button-text);
  border: 1px solid @EDGE@;
  border-radius: 4px;
  padding: 3px 28px 3px 8px;
  min-height: 20px;
}
QComboBox:hover {
  background: @FACE_HOVER@;
}
QComboBox:on {
  background: @FACE_PRESSED@;
}
QComboBox:disabled {
  color: palette(mid);
  border-color: rgba(@SHADOW_RGB@, 0.10);
}
QComboBox::drop-down {
  background: transparent;
  border: none;
  width: 24px;
  subcontrol-origin: padding;
  subcontrol-position: center right;
  right: 2px;
}
QComboBox::down-arrow {
  width: 9px;
  height: 9px;
  image: url(@ICON:combo_triangle@);
}
QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected {
  background: palette(highlight);
  color: palette(highlighted-text);
}
QWidget#inspectorSectionBody QLineEdit,
QWidget#inspectorSectionBody QSpinBox,
QWidget#inspectorSectionBody QDoubleSpinBox,
QWidget#inspectorSectionBody QComboBox,
QWidget#inspectorSectionBody QPlainTextEdit {
  border: 1px solid @EDGE@;
  border-radius: 4px;
  padding: 2px 6px;
}
QWidget#inspectorSectionBody QSpinBox,
QWidget#inspectorSectionBody QDoubleSpinBox {
  padding: 2px 42px 2px 5px;
  min-width: 36px;
}
QWidget#inspectorSectionBody QAbstractSpinBox::up-button, QWidget#inspectorSectionBody QAbstractSpinBox::down-button {
  width: 20px;  /* two fields side by side fit the panel */
}
QWidget#inspectorSectionBody QAbstractSpinBox::down-button {
  right: 22px;
}
QWidget#inspectorSectionBody QComboBox {
  padding: 2px 28px 2px 8px;
}
QWidget#inspectorSectionBody QLineEdit:focus,
QWidget#inspectorSectionBody QSpinBox:focus,
QWidget#inspectorSectionBody QDoubleSpinBox:focus,
QWidget#inspectorSectionBody QPlainTextEdit:focus {
  border: 1px solid palette(highlight);
}
QWidget#inspectorSectionBody QComboBox:focus {
  border: 1px solid @EDGE@;
}
QCheckBox::indicator, QRadioButton::indicator {
  width: 14px;
  height: 14px;
  background: @FACE@;
  border: 1px solid @EDGE@;
}
QCheckBox::indicator {
  border-radius: 3px;
}
QRadioButton::indicator {
  border-radius: 8px;
}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {
  border-color: @EDGE_HOVER@;
}
QCheckBox::indicator:checked, QCheckBox::indicator:indeterminate {
  background: palette(highlight);
  border-color: palette(highlight);
  image: url(@ICON:checkbox_tick@);
}
QRadioButton::indicator:checked {
  background: qradialgradient(cx: 0.5, cy: 0.5, radius: 0.5, fx: 0.5, fy: 0.5,
    stop: 0 rgb(@ACCENT_RGB@), stop: 0.42 rgb(@ACCENT_RGB@), stop: 0.5 @FACE@, stop: 1 @FACE@);
}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {
  background: palette(window);
  border-color: rgba(@SHADOW_RGB@, 0.12);
}
QCheckBox::indicator:checked:disabled {
  background: rgba(@SHADOW_RGB@, 0.25);
}
QTabWidget::pane {
  border: none;
  border-top: 1px solid @EDGE@;
  top: -1px;
}
QTabBar {
  background: transparent;
  border: none;
  border-radius: 0px;
  padding: 0px;
}
QTabBar::tab {
  background: transparent;
  color: palette(mid);
  border: none;
  border-bottom: 3px solid transparent;
  border-radius: 0px;
  padding: 5px 14px 3px 14px;
  margin: 0px;
  font-weight: normal;
}
QTabBar::tab:hover:!selected {
  background: transparent;
  color: palette(text);
  border-bottom: 3px solid rgba(@SHADOW_RGB@, 0.12);
}
QTabBar::tab:selected, QTabBar::tab:selected:hover {
  background: transparent;
  color: palette(text);
  border: none;
  border-bottom: 3px solid palette(highlight);
}
QToolButton#navigationItem {
  border-radius: 0px;
}
QToolButton#navigationItem:checked, QToolButton#navigationItem:checked:hover {
  background: palette(highlight);
  color: palette(highlighted-text);
  font-weight: normal;
}
QListWidget#chartList::item {
  border-radius: 0px;
}
QListWidget#chartList::item:selected {
  background: palette(highlight);
  color: palette(highlighted-text);
}
QScrollBar:vertical {
  background: transparent;
  width: 10px;
  margin: 0px;
}
QScrollBar:horizontal {
  background: transparent;
  height: 10px;
  margin: 0px;
}
QScrollBar::handle {
  background: rgba(@SHADOW_RGB@, 0.28);
  border-radius: 3px;
  margin: 2px;
}
QScrollBar::handle:vertical {
  min-height: 24px;
}
QScrollBar::handle:horizontal {
  min-width: 24px;
}
QScrollBar::handle:hover {
  background: rgba(@SHADOW_RGB@, 0.45);
}
QScrollBar::add-line, QScrollBar::sub-line {
  width: 0px;
  height: 0px;
}
QScrollBar::add-page, QScrollBar::sub-page {
  background: transparent;
}
"""


def _yaru_sheet(app: QApplication, qss: str) -> str:
    """The macOS sheet as Linux wears it: Yaru's reds, Ubuntu's controls, sizes in the desktop's points.

    The sheet's sizes are written against macOS's 13-point text; a Linux desktop's text is smaller in points (11
    in Ubuntu) and every one of them scales with it, so a caption stays smaller than the text around it.
    """
    for mac, yaru in _YARU_REDS.items():
        qss = qss.replace(mac, yaru)
    base = app.font().pointSizeF()
    if base > 0:
        qss = re.sub(
            r"font-size:\s*(\d+(?:\.\d+)?)pt",
            lambda m: f"font-size: {round(float(m.group(1)) * base / 13.0, 1):g}pt",
            qss,
        )
    plain = re.search(r"^QPushButton \{[^}]*\}\n", qss, flags=re.MULTILINE)
    at = plain.end() if plain else len(qss)
    return qss[:at] + _UBUNTU_BUTTONS + qss[at:] + _UBUNTU_CONTROLS


def resolve_app_style(preference: str | None = None) -> str:
    """Return a valid app-style key, falling back to automatic.

    An unknown value reads as automatic rather than as "no stylesheet": a typo
    in the catalogue, or a Qt style or stylesheet path chosen in an older
    version (``qt:...``, ``file:...``), should leave the app looking normal
    rather than unstyled.
    """
    clean = str(preference or "").strip()
    if not clean:
        clean = str(get_value(CONFIG_APP_STYLE, "") or "").strip()

    lowered = clean.lower()
    return lowered if lowered in APP_STYLE_QSS else APP_STYLE_AUTOMATIC


#: Light, dark, or as the desktop is: for whichever style. "Dark" used to be a style of its own (the Fluent sheet,
#: dark); a stored ``app_style: dark`` still reads as dark, on this desktop's own sheet.
CONFIG_APP_APPEARANCE: str = "app_appearance"
APP_APPEARANCES: tuple[tuple[str, str], ...] = (
    ("light", "Light"),
    ("dark", "Dark"),
    ("system", "Same as the system"),
)


def resolve_app_appearance(preference: str | None = None) -> str:
    """Return "light", "dark" or "system": *preference*, else what the catalogue says, else light."""
    clean = str(preference or get_value(CONFIG_APP_APPEARANCE, "") or "").strip().lower()
    if not clean and str(get_value(CONFIG_APP_STYLE, "") or "").strip().lower() == "dark":
        clean = "dark"
    return clean if clean in dict(APP_APPEARANCES) else "light"


def _wants_dark(app: QApplication, appearance: str) -> bool:
    """Whether *appearance* is dark here: "system" asks the desktop, with no scheme of the application's own."""
    if appearance != "system":
        return appearance == "dark"
    hints = app.styleHints()
    hints.unsetColorScheme()
    return hints.colorScheme() == Qt.ColorScheme.Dark


_combo_init_patched = False


def _frameless_combo_popups() -> None:
    """Give every combo's pop-up container a frameless sheet as the combo is made.

    On macOS the container paints a grey menu panel inside the pop-up window,
    which the system already frames with its rounded edge and shadow: two
    frames. In the Linux style the list lay inside the container's own frame:
    two again. One card in every style, so a list made before a change of style
    is right after it. The application's sheet does not reach that private widget, a
    sheet on the container itself does. Set once per combo, when it is built
    (every combo here is built from Python, subclasses included) - not from
    an application-wide event filter, which crashed PySide on objects being
    destroyed.
    """
    global _combo_init_patched
    if _combo_init_patched:
        return
    original = QtWidgets.QComboBox.__init__

    def init(self: QtWidgets.QComboBox, *args: object, **kwargs: object) -> None:
        original(self, *args, **kwargs)
        container = self.view().parentWidget()
        if container is None or container.styleSheet():
            return
        from libreui.widgets.sf_widgets import style_combo_popup

        style_combo_popup(self, container)

    QtWidgets.QComboBox.__init__ = init  # type: ignore[method-assign]
    _combo_init_patched = True


#: Selectors Cocoa draws better than any sheet: a plain push button (in a button box too), and the box of a check
#: box or an option button, in any state.
_NATIVE_MAC_SELECTOR = re.compile(
    r"^(?:QDialogButtonBox\s+)?QPushButton(?::[a-z-]+)*$|^(?:QCheckBox|QRadioButton)::indicator(?::[a-z-]+)*$"
)
#: What such a rule may still say without taking the drawing from Cocoa.
_NATIVE_MAC_KEPT = ("icon-size",)


def _without_native_mac_rules(qss: str) -> str:
    """*qss* without what it says about the controls in ``_NATIVE_MAC_SELECTOR``, bar ``_NATIVE_MAC_KEPT``."""
    qss = re.sub(r"/\*.*?\*/", "", qss, flags=re.DOTALL)

    def rule(match: re.Match[str]) -> str:
        selectors = [part.strip() for part in match.group(1).split(",")]
        if not all(_NATIVE_MAC_SELECTOR.match(selector) for selector in selectors):
            return match.group(0)
        kept = [d.strip() for d in match.group(2).split(";") if d.strip().startswith(_NATIVE_MAC_KEPT)]
        return f"{match.group(1).strip()} {{ {'; '.join(kept)}; }}\n" if kept else ""

    return re.sub(r"([^{}]+)\{([^{}]*)\}", rule, qss)


def _native_mac_controls(app: QApplication, qss: str, dark: bool) -> str:
    """On macOS, buttons, check boxes and option buttons as Cocoa draws them, in the theme's light or dark.

    The system's settings (Preview's, say) are the model: a check box is a rounded square filled with the accent
    and a white tick when on, a thin edge when off. Qt's macOS style draws exactly those - NSButton's - so long as
    no sheet draws them itself (the Dark theme's Fluent sheet does: its rules for them go), and in the
    appearance the application asks for: the theme's, not the desktop's, or a dark desktop drew dark controls on
    the light theme's cards.
    """
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    # The notes' ground is solid: over a see-through one Cocoa draws the scroll bar in the wrong shade.
    panel = _MAC_PANEL.replace("@PANEL_FIELD@", "#2f2f2f" if dark else "#e7e7e7")
    panel = themed_qss(panel, "dark" if dark else "light")[0] if _icons.mac_look() else ""
    return _without_native_mac_rules(qss) + _MAC_COLOURED_BUTTONS + panel


#: Chart properties as the inspector of Apple's SF Symbols: soft grey fields with no edge, segments of one bar. Its
#: menus and switches paint themselves (sf_widgets.PanelCombo, PanelCheck). The Mac's own style only, not Linux's,
#: which is made from the same sheet.
_MAC_PANEL = """
QWidget[inspectorPage="true"] QFrame[card="true"], QWidget[inspectorPage="true"] QWidget[card="true"] {
  background: rgba(@SHADOW_RGB@, 0.035);
}
QWidget[inspectorPage="true"] QLineEdit, QWidget[inspectorPage="true"] QPlainTextEdit,
QWidget[inspectorPage="true"] QAbstractSpinBox,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QLineEdit,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QPlainTextEdit,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QSpinBox,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QDoubleSpinBox {
  background: rgba(@SHADOW_RGB@, 0.07);
  border: 1px solid transparent;
  border-radius: 6px;
}
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QSpinBox,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QDoubleSpinBox {
  min-height: 18px;
  padding: 2px 24px 2px 6px;
}
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QComboBox:editable {
  background: rgba(@SHADOW_RGB@, 0.07);
  border: 1px solid transparent;
}
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QComboBox:editable:focus {
  border: 1px solid palette(highlight);
}
QWidget[inspectorPage="true"] QAbstractSpinBox::up-button, QWidget[inspectorPage="true"] QAbstractSpinBox::down-button {
  background: transparent;
}
QWidget[inspectorPage="true"] QLineEdit:focus, QWidget[inspectorPage="true"] QPlainTextEdit:focus,
QWidget[inspectorPage="true"] QAbstractSpinBox:focus,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QLineEdit:focus,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QPlainTextEdit:focus,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QSpinBox:focus,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QDoubleSpinBox:focus {
  border: 1px solid palette(highlight);
}
QWidget[inspectorPage="true"] QAbstractSpinBox QLineEdit, QWidget[inspectorPage="true"] QComboBox QLineEdit,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QAbstractSpinBox QLineEdit,
QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QComboBox QLineEdit {
  background: transparent;
  border: none;
  padding: 0;
  min-height: 0;
}
QWidget[inspectorPage="true"] QAbstractItemView QLineEdit {
  background: palette(base);
  border: 1px solid palette(highlight);
  border-radius: 0;
}
QWidget[inspectorPage="true"] QPlainTextEdit, QWidget[inspectorPage="true"] QWidget#inspectorSectionBody QPlainTextEdit {
  background: @PANEL_FIELD@;
}
QTableView[bandedRows="true"],
QTableView#dataTable[bandedRows="true"] {
  selection-background-color: transparent;
  selection-color: palette(text);
  alternate-background-color: transparent;  /* sf_widgets.RowBand draws them, rounded */
  outline: 0;
  show-decoration-selected: 0;
}
QListView[bandedList="true"] {
  background: palette(base); border: 1px solid rgba(@SHADOW_RGB@, 0.10); border-radius: 8px; padding: 3px;
  font-size: 14pt; outline: 0; show-decoration-selected: 0;
}
QListView[bandedList="true"]::item {
  min-height: 28px; margin: 1px 0; padding: 0 8px; border: none; border-radius: 6px; color: palette(text);
}
QListView[bandedList="true"]::item:hover { background: rgba(@SHADOW_RGB@, 0.05); }
QListView[bandedList="true"]::item:selected,
QListView[bandedList="true"]::item:selected:active,
QListView[bandedList="true"]::item:selected:!active { background: rgba(@SHADOW_RGB@, 0.13); color: palette(text); }
QListView[bandedList="true"]::indicator { width: 16px; height: 16px; }
TidyMenu {
  background: palette(base); border: 1px solid rgba(@SHADOW_RGB@, 0.16); border-radius: 10px;
  padding: 5px; font-size: 13pt;
}
TidyMenu::item { padding: 5px 14px 5px 10px; border-radius: 5px; background: transparent; color: palette(text); }
TidyMenu::item:selected { background: palette(highlight); color: palette(highlighted-text); }
TidyMenu::item:disabled { background: transparent; color: rgba(@SHADOW_RGB@, 0.32); }
TidyMenu::right-arrow { width: 9px; height: 9px; margin-right: 6px; }
TidyMenu::separator { height: 1px; margin: 5px 10px; background: rgba(@SHADOW_RGB@, 0.10); }
QToolButton#titleBarSidebarButton, QToolButton#titleBarSidebarButton:checked {
  background: rgba(@SHADOW_RGB@, 0.03); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: 18px; padding: 0;
}
QToolButton#titleBarSidebarButton:hover { background: rgba(@SHADOW_RGB@, 0.08); }
QFrame#inspectorHost { background: palette(base); border: none; }
QFrame#chartJumpBar { border-bottom: none; }
QWidget#chartToolRow { background: palette(base); border: none; border-bottom: 1px solid rgba(@SHADOW_RGB@, 0.10); }
QToolButton#chartJumpTitle {
  background: rgba(@SHADOW_RGB@, 0.03); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: 18px;
  padding: 0 24px 0 12px; font-weight: 700;
}
QToolButton#chartJumpTitle:hover { background: rgba(@SHADOW_RGB@, 0.07); }
QToolButton#chartJumpTitle:pressed, QToolButton#chartJumpTitle:open { background: rgba(@SHADOW_RGB@, 0.14); }
QToolButton#chartJumpTitle::menu-indicator { right: 12px; }
QToolButton#chartViewMode {
  background: transparent; border: none; border-radius: 14px; padding: 0 22px 0 10px; min-height: 28px; font-size: 13pt;
}
QToolButton#barTextButton { background: transparent; border: none; border-radius: 14px; padding: 0 10px; font-size: 13pt; }
QToolButton#barTextButton:hover { background: rgba(@SHADOW_RGB@, 0.07); }
QToolButton#barTextButton:pressed { background: rgba(@SHADOW_RGB@, 0.14); }
QToolButton#chartViewMode:hover { background: rgba(@SHADOW_RGB@, 0.07); }
QToolButton#chartViewMode:pressed, QToolButton#chartViewMode:open { background: rgba(@SHADOW_RGB@, 0.14); }
QToolButton#chartViewMode::menu-indicator { right: 8px; }
QLabel#chartJumpPlace { color: rgba(@SHADOW_RGB@, 0.55); font-size: 11pt; padding-left: 8px; }
QFrame#chartNavPill {
  background: rgba(@SHADOW_RGB@, 0.03); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: 18px;
}
QLineEdit#catalogSearchField[capsule="true"] { border-radius: 18px; padding: 3px 10px; min-height: 28px; }
QFrame#chartNavPill QToolButton#chartJumpArrow { border-radius: 14px; padding: 0; }
QFrame#chartNavPill QToolButton#chartToolButton:checked { background: rgba(@SHADOW_RGB@, 0.16); }
QTableView[bandedRows="true"]::item { padding: 2px 8px; }
QTableView[bandedRows="true"]::item:hover,
QTableView#dataTable[bandedRows="true"]::item:hover { background: transparent; }
QTableView[bandedRows="true"]::item:selected,
QTableView[bandedRows="true"]::item:selected:active,
QTableView[bandedRows="true"]::item:selected:!active,
QTableView#dataTable[bandedRows="true"]::item:selected,
QTableView#dataTable[bandedRows="true"]::item:selected:active,
QTableView#dataTable[bandedRows="true"]::item:selected:!active {
  background: transparent;
  color: palette(text);
}
QTableView[bandedRows="true"] QHeaderView,
QTableView#dataTable[bandedRows="true"] QHeaderView { background: transparent; border: none; }
QTableView[bandedRows="true"] QHeaderView::section:horizontal,
QTableView#dataTable[bandedRows="true"] QHeaderView::section:horizontal {
  background: palette(base);
  color: rgba(@SHADOW_RGB@, 0.55);
  border: none;
  border-bottom: 1px solid rgba(@SHADOW_RGB@, 0.10);
  padding: 4px 8px 4px 11px;  /* over the values, which Qt insets 3 more */
  font-size: 11pt;
  font-weight: 500;
}
QTableView[bandedRows="true"] QHeaderView::section:horizontal:!last,
QTableView#dataTable[bandedRows="true"] QHeaderView::section:horizontal:!last {
  border-right: 1px solid qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 transparent, stop:0.24 transparent,
    stop:0.25 rgba(@SHADOW_RGB@, 0.18), stop:0.75 rgba(@SHADOW_RGB@, 0.18), stop:0.76 transparent, stop:1 transparent);
}
QTableView[bandedRows="true"] QHeaderView::section:horizontal:only-one { border-right: none; }
QLabel#cardSubtitle { color: rgba(@SHADOW_RGB@, 0.55); font-size: 11pt; font-weight: 400; padding-left: 3px; }
QLabel#editTitle { font-weight: 700; }
QPushButton#editPill {
  background: rgba(@SHADOW_RGB@, 0.05); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: 18px;
  padding: 0 14px; font-weight: 500; min-height: 34px; max-height: 34px;
}
QPushButton#editPill:hover { background: rgba(@SHADOW_RGB@, 0.10); }
QPushButton#editPill[done="true"] { background: #0A6CF0; border-color: #0A6CF0; color: white; font-weight: 600; }
QPushButton#editPill[done="true"]:hover { background: #095FD3; }
QFrame#tableInfo { background: rgba(@SHADOW_RGB@, 0.05); border: none; border-radius: 8px; }
QPlainTextEdit#tableNotes { background: palette(base); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: 6px; }
QListWidget#tableMenuList { background: transparent; border: none; }
QTableView[bandedRows="true"]::corner { background: transparent; border: none; }
QTableView[bandedRows="true"] QTableCornerButton::section {
  background: palette(base);
  border: none;
  border-bottom: 1px solid rgba(@SHADOW_RGB@, 0.10);
}
QAbstractItemView[fusionDrawn="true"] QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QAbstractItemView[fusionDrawn="true"] QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QAbstractItemView[fusionDrawn="true"] QScrollBar::handle { background: rgba(@SHADOW_RGB@, 0.28); border-radius: 3px; margin: 2px; }
QAbstractItemView[fusionDrawn="true"] QScrollBar::handle:vertical { min-height: 28px; }
QAbstractItemView[fusionDrawn="true"] QScrollBar::handle:horizontal { min-width: 28px; }
QAbstractItemView[fusionDrawn="true"] QScrollBar::add-line, QAbstractItemView[fusionDrawn="true"] QScrollBar::sub-line { width: 0; height: 0; }
QAbstractItemView[fusionDrawn="true"] QScrollBar::add-page, QAbstractItemView[fusionDrawn="true"] QScrollBar::sub-page { background: transparent; }
QFrame#segmentedControl { background: rgba(@SHADOW_RGB@, 0.065); border-radius: 6px; }
QFrame#segmentedControl[iconSegments="true"] { border-radius: 6px; }
QFrame#segmentedControl > QToolButton#segment,
QFrame#segmentedControl > QToolButton#segment[iconSegment="true"] { border-radius: 5px; }
QFrame#segmentedControl > QToolButton#segment:checked {
  background: rgba(@SHADOW_RGB@, 0.17);
  border: 1px solid transparent;
}
"""

#: The window's bars, the same on every system: capsules as tall as each other, the chart's name and its view as
#: pop-ups, the chart's two rows on one ground. Under the Mac's own style _MAC_PANEL says it, with its own shades.
_SHARED_BARS = """
QFrame#inspectorHost { background: palette(base); border: none; }
QFrame#chartJumpBar { border-bottom: none; }
QWidget#chartToolRow { background: palette(base); border: none; border-bottom: 1px solid rgba(@SHADOW_RGB@, 0.10); }
QFrame#chartNavPill {
  background: rgba(@SHADOW_RGB@, 0.03); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: @BAR_RADIUS@px;
}
QFrame#chartNavPill QToolButton#chartToolButton, QFrame#chartNavPill QToolButton#chartJumpArrow {
  border-radius: @BAR_INNER@px; padding: 0;
}
QToolButton#chartJumpTitle {
  background: rgba(@SHADOW_RGB@, 0.03); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: @BAR_RADIUS@px;
  padding: 0 24px 0 12px; min-height: 34px; max-height: 34px;
}
QToolButton#chartJumpTitle:hover { background: rgba(@SHADOW_RGB@, 0.07); }
QToolButton#chartViewMode, QToolButton#barTextButton {
  background: transparent; border: none; border-radius: @BAR_INNER@px; min-width: 0; min-height: 28px;
  max-height: 28px;
}
QToolButton#chartViewMode { padding: 0 22px 0 10px; }
QToolButton#barTextButton { padding: 0 10px; }
QToolButton#chartViewMode:hover, QToolButton#barTextButton:hover { background: rgba(@SHADOW_RGB@, 0.07); }
QToolButton#chartViewMode:pressed, QToolButton#barTextButton:pressed { background: rgba(@SHADOW_RGB@, 0.14); }
QToolButton#chartJumpTitle::menu-indicator, QToolButton#chartViewMode::menu-indicator {
  image: url(@ICON:chevron_down@); width: 9px; height: 6px;
  subcontrol-origin: padding; subcontrol-position: center right; right: 10px;
}
QLabel#chartJumpPlace { color: rgba(@SHADOW_RGB@, 0.55); padding-left: 8px; }
QLineEdit#catalogSearchField[capsule="true"] {
  border-radius: @BAR_RADIUS@px; padding: 3px 10px; min-height: 28px;
}
QPushButton#editPill { border-radius: @BAR_RADIUS@px; }
QLabel#editTitle { font-weight: 700; }
QFrame#tableInfo { background: rgba(@SHADOW_RGB@, 0.05); border: none; border-radius: 8px; }
QPlainTextEdit#tableNotes { background: palette(base); border: 1px solid rgba(@SHADOW_RGB@, 0.12); border-radius: 6px; }
QListWidget#tableMenuList { background: transparent; border: none; }
"""

#: The corners of a capsule and of the buttons in it: Fluent's, and GNOME's.
_BAR_CORNERS = {"fluent": (8, 5), "yaru": (6, 4)}


def _shared_bars(yaru: bool) -> str:
    """_SHARED_BARS with the corners of the system's own controls."""
    outer, inner = _BAR_CORNERS["yaru" if yaru else "fluent"]
    return _SHARED_BARS.replace("@BAR_RADIUS@", str(outer)).replace("@BAR_INNER@", str(inner))


#: The buttons Cocoa has no colour for - the accent's, the red of one that deletes - keep the sheet's colours on
#: a Cocoa push button's shape: as round, words of the same weight, and the same 24-point face (a 20-point one
#: looked small beside Cocoa's in every dialog). A layout counts a Cocoa button by a rect 4 points below its
#: widget's top and 8 above its bottom, its face starting at that rect's top; it counts a coloured one the same
#: way in a plain row, so there the coloured one is the face alone and lines up (Localization's New language...
#: and Remove...). A dialog's button box counts the coloured one by its whole widget: there 4 points above the
#: face put it on the Cocoa one's line. A red one is counted by its whole widget everywhere, its face 4 points
#: down as in the box (mark_destructive_button): the margins a layout reads were Cocoa's only until the button
#: changed parent, then none. Across, a Cocoa button's face fills its widget: no side margin, or a red or blue
#: one stood 6 points further in than its neighbours (Clear log, Restore, Delete off the dialog's edge, 14
#: points from the next button instead of 8). The Fluent sheet's took their shape from its plain-button rule,
#: gone on macOS.
_MAC_COLOURED_BUTTONS = """
QPushButton[primary="true"], QPushButton[accent="true"], QPushButton[destructive="true"],
QDialogButtonBox QPushButton[primary="true"], QMessageBox QPushButton[primary="true"],
QPushButton#primaryDialogButton {
  border-radius: 6px;
  padding: 2px 14px;
  min-height: 18px;
  max-height: 18px;
  margin: 0px;
  font-weight: normal;
}
QDialogButtonBox QPushButton[primary="true"], QDialogButtonBox QPushButton[accent="true"],
QFrame#fileProjectsPanel QPushButton[primary="true"],
QPushButton[destructive="true"], QDialogButtonBox QPushButton#primaryDialogButton {
  margin: 4px 0px 0px 0px;
}
/* Up, Down and Delete share a narrow panel's row: the red one keeps its whole word. */
QFrame#seriesSelectorCard QPushButton[destructive="true"] {
  padding: 2px 4px;
}
"""


_SEE_THROUGH_EDGE = re.compile(r"(border:\s*1px solid\s+)rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)")


def _solid_edges(qss: str, ground: QtGui.QColor) -> str:
    """*qss* with each see-through one-pixel edge in the solid colour it makes on *ground*.

    Qt draws a rounded edge as four arcs that overlap where they meet: a see-through one is darker there, four
    or eight dots on every circle and capsule.
    """
    def solid(match: re.Match[str]) -> str:
        share = float(match[5])
        if not 0 < share < 1:
            return match[0]
        red, green, blue = (round(int(ink) * share + under * (1 - share)) for ink, under in zip(
            match.group(2, 3, 4), (ground.red(), ground.green(), ground.blue())))
        return f"{match[1]}rgb({red}, {green}, {blue})"

    return _SEE_THROUGH_EDGE.sub(solid, qss)


@contextlib.contextmanager
def _without_collection() -> Iterator[None]:
    """Python's garbage collector held back. Qt goes through every widget to dress it, and calls Python on the way
    (changeEvent, event filters): a collection started there destroys abandoned widgets that Qt is still to reach,
    and the program crashes."""
    collecting = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if collecting:
            gc.enable()


@_without_collection()
def apply_platform_style(
    app: QApplication, preference: str | None = None, appearance: str | None = None, *, extra: str = "",
    sheet: str | None = None,
) -> PlatformStyle:
    """Apply the configured theme or Qt style.

    ``preference`` overrides what the catalogue says, so the settings dialog can
    show a choice before committing it; ``appearance`` does the same for light or dark. ``extra`` is a program's own
    rules, with the sheets' tokens and ``url(@ICON:name@)``: they come last, so they win over a rule as specific.
    ``sheet`` is used in place of the style's own file: the style editor's text.

    Every path here sets *both* the stylesheet and the palette, including to
    nothing.  A style change has to undo the previous one completely: leaving a
    dark palette under a light sheet is how a theme switcher produces a window
    that belongs to neither theme.
    """
    system = platform.system().lower()
    style_key = resolve_app_style(preference)

    if style_key == APP_STYLE_AUTOMATIC:
        qss_name = _automatic_qss_name()
    else:
        qss_name, _palette = APP_STYLE_QSS[style_key]
    palette_key = "dark" if _wants_dark(app, resolve_app_appearance(appearance)) else "light"
    yaru = style_key == "linux" or (_is_linux_desktop(system) and str(qss_name).startswith("macos_native"))
    if yaru:
        palette_key = f"yaru_{palette_key}"

    qss, path = _load_qss(qss_name) if qss_name else ("", None)
    if sheet is not None:
        qss = sheet
    if yaru and qss:
        qss = _yaru_sheet(app, qss)
    mac_look = system == "darwin" and not yaru and str(qss_name).startswith("macos_native")
    if qss and not mac_look:
        qss += _shared_bars(yaru)
    if qss:
        qss += CONTROLS_QSS
    # Labels follow the sheet, not the machine: the Windows 11 look on a Mac writes "Title", not "Title:".
    from libreui.styles.widgets import set_label_colon

    set_label_colon(str(qss_name).startswith("macos") and not yaru if qss_name else None)

    # No app.setStyle() override here, deliberately: macos_native.qss's own
    # header explains why most standard controls (QMenu, QScrollBar,
    # QLineEdit...) are left unstyled on purpose - Qt's native Aqua/Fluent
    # style plugins already draw those authentically (QPushButton,
    # QComboBox and QCheckBox are the exceptions that file's own header
    # explains too), and forcing Fusion app-wide to fix one narrow
    # rendering gap (see apply_fusion_for_item_view_styling below) would
    # throw that away for every other widget in the application. The gap
    # gets a surgical fix
    # instead, on just the specific views that need it.

    # Read the sheet first, then theme it: themed_qss hands back the palette it
    # resolved, and the palette has to be installed even when there is no sheet
    # to go with it - a desktop with no QSS of its own still gets the theme's
    # colours through Qt.
    themed, palette = themed_qss(qss or "", palette_key)
    themed = substitute_ui_font(themed)
    # Images a sheet needs (a combo's chevrons): url(@ICON:name@), drawn from
    # the system's own symbols rather than shipped as artwork.
    _icons._ACTIVE_THEME_IS_DARK = palette.dark  # before the images: their ink is the theme's
    _icons._MONOCHROME_ICONS = yaru  # the Linux style's sidebars: one ink, not coloured tiles
    _icons._MAC_LOOK = mac_look
    themed = _substitute_qss_symbols(themed)
    own = _substitute_qss_symbols(themed_qss(extra, palette_key)[0]) if extra else ""
    if system == "darwin" and not yaru:
        themed = _native_mac_controls(app, themed, palette.dark)
    elif system == "darwin":  # the Linux style on a Mac: GNOME's controls, in the theme's light or dark
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark if palette.dark else Qt.ColorScheme.Light)
    _icons._ACTIVE_THEME_IS_DARK = palette.dark
    themed += own
    if _icons.mac_look():
        themed = _solid_edges(themed, palette.qpalette().color(QtGui.QPalette.ColorRole.Base))
    app.setPalette(palette.qpalette())

    if not themed:
        # Nothing to install, so clear whatever the previous choice left rather
        # than leaving half of it behind.
        app.setStyleSheet("")
        return PlatformStyle(system, None)

    app.setStyleSheet(themed)
    _frameless_combo_popups()
    return PlatformStyle(system, path)


def apply_fusion_for_item_view_styling(view: QWidget) -> None:
    """Force Fusion on one view whose selection/header styling must render
    as this application's own QSS says, not as the native platform style's
    own approximation of it.

    The narrow case this exists for: TableListPanel and TablePreviewPanel
    both style QAbstractItemView selection (a rounded "capsule" on the
    sidebar, a flat highlight on the file list) and header colours
    directly, and the native macOS and Windows Qt styles paint a fair
    amount of that themselves - a table's selected-row highlight in
    particular - in ways a stylesheet cannot always override. Fusion draws
    itself entirely from the palette and the stylesheet, so it is the one
    Qt style guaranteed to render what these files actually say.

    Scoped to the one view that needs it via ``QWidget.setStyle`` rather
    than ``QApplication.setStyle`` - the rest of the application keeps
    whatever native style (or Fusion, if that is what was actually chosen)
    it already had. See macos_native.qss's own header for why every other
    standard control is deliberately left native.

    The scroll bars are put back on the application's style afterwards,
    and that is not a detail: a widget's style *is* inherited by its
    children, so Fusion on the view reached the two scroll bars as well
    and drew them as Fusion draws them with no stylesheet to follow - a
    square black handle between two stepper arrows, beside the rounded
    native ones on every other scrolling widget in the window. Nothing
    about a scroll bar was the reason for Fusion here; the selection and
    the header were.
    """
    # The sheets draw the scroll bars of a view so marked: a bar with no style of its own takes the view's, Fusion.
    view.setProperty("fusionDrawn", True)
    # Owned by the view: QWidget.setStyle does not take ownership, and an
    # unowned Python style was freed while the view still drew with it - a
    # "QCommonStyle already deleted" seen at random, a crash at worst.
    fusion = QtWidgets.QStyleFactory.create("Fusion")
    fusion.setParent(view)
    view.setStyle(fusion)

    for reader in ("verticalScrollBar", "horizontalScrollBar"):
        # getattr: the helper's argument is a QWidget, and only a scroll
        # area has these. Nothing else needs putting back.
        scrollbar = getattr(view, reader, None)
        bar = scrollbar() if callable(scrollbar) else None
        if isinstance(bar, QtWidgets.QScrollBar):
            # None is the application's style. Asking for it (QApplication.style()) could return the Python
            # object of a style freed earlier at the same address: "already deleted", seen at random.
            bar.setStyle(None)


# ----------------------------------------------------------------------
