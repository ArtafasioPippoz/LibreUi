"""The Mac's traffic lights lowered to the line of the window's own toolbar, as every app with a toolbar has them.

AppKit places them: a window with a toolbar in the unified style has them 26 points down instead of 16. The toolbar
is empty - ours is drawn by Qt under it, and still gets the mouse.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget

from libreui.styles.icons import _sf_symbol_bridge
from libreui.logger import applogger
from libreui.widgets.sf_widgets import TOOLBAR_HEIGHT

#: How far down the window's top edge the lights, the capsules and the search have their centre.
TOOLBAR_LINE: int = TOOLBAR_HEIGHT // 2
_UNIFIED, _TITLE_HIDDEN, _NO_SEPARATOR = 3, 1, 1  # NSWindowToolbarStyle, NSWindowTitleVisibility, NSTitlebarSeparator


def lower_traffic_lights(window: QWidget) -> bool:
    """Give *window* its empty toolbar (in full screen, none: macOS would show it as a strip); False if it cannot."""
    if QGuiApplication.platformName() != "cocoa":
        return False
    appkit = _sf_symbol_bridge()
    if appkit is None:
        return False
    try:
        import objc  # type: ignore[import-not-found]

        native: Any = objc.objc_object(c_void_p=int(window.winId())).window()
        if native is None:
            return False
        toolbar = native.toolbar()
        if window.isFullScreen():
            if toolbar is not None:
                native.setToolbar_(None)
            return False
        if toolbar is None:
            native.setToolbar_(appkit.NSToolbar.alloc().initWithIdentifier_("libreui"))
        native.setToolbarStyle_(_UNIFIED)
        native.setTitleVisibility_(_TITLE_HIDDEN)
        native.setTitlebarSeparatorStyle_(_NO_SEPARATOR)
        return True
    except Exception as error:  # the lights stay at the window's own place: nothing else depends on them
        applogger.warning("The window buttons could not be lowered to the toolbar: %s", error)
        return False
