"""The rules of the controls that came from PhotoLibre, the same on every system: added to whichever sheet is worn.

With the sheets' own tokens (palettes.py); a program that applies a style sheet of its own can add them to it too.
"""
from __future__ import annotations

CONTROLS_QSS = """
/* widgets.button_track.ButtonTrack */
QFrame#buttonTrack { background: rgba(@SHADOW_RGB@, 0.07); border: none; border-radius: 8px; }
QFrame#buttonTrack QPushButton, QFrame#buttonTrack QToolButton {
  background: transparent;
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 3px 12px;
  min-height: 18px;
}
QFrame#buttonTrack QPushButton:hover, QFrame#buttonTrack QToolButton:hover { background: rgba(@SHADOW_RGB@, 0.06); }
QFrame#buttonTrack QPushButton:checked, QFrame#buttonTrack QToolButton:checked {
  background: @RAISED@;
  border: 1px solid rgba(@SHADOW_RGB@, 0.10);
  font-weight: 600;
}
QFrame#buttonTrack QPushButton:focus, QFrame#buttonTrack QToolButton:focus {
  border: 1px solid rgba(@ACCENT_RGB@, 0.75);
}
QFrame#buttonTrack QPushButton:disabled, QFrame#buttonTrack QToolButton:disabled { color: palette(mid); }

/* widgets.pill_bar.PillBar */
QFrame#pillBar {
  background: palette(base);
  border: 1px solid rgba(@SHADOW_RGB@, 0.12);
  border-radius: 19px;
}
QFrame#pillBarSeparator { background: rgba(@SHADOW_RGB@, 0.12); border: none; }
QFrame#pillBar QToolButton#pillBarButton {
  background: transparent;
  border: none;
  border-radius: 14px;
  padding: 0;
  min-width: 28px;
  max-width: 28px;
  min-height: 28px;
  max-height: 28px;
}
/* The three dots (MoreMenu) already say that there is a menu: no chevron. */
QFrame#pillBar QToolButton#pillBarButton::menu-indicator { image: none; width: 0; }
QFrame#pillBar QToolButton#pillBarButton[menu="true"] {
  min-width: 38px;
  max-width: 38px;
  padding-right: 10px;
  border-radius: 8px;
}
QFrame#pillBar QToolButton#pillBarButton[menu="true"]::menu-indicator {
  image: url(@ICON:chevron_down@);
  width: 8px;
  height: 5px;
  subcontrol-origin: border;
  subcontrol-position: center right;
  right: 6px;
}
QFrame#pillBar QToolButton#pillBarButton:hover { background: rgba(@SHADOW_RGB@, 0.07); }
QFrame#pillBar QToolButton#pillBarButton:pressed { background: rgba(@ACCENT_RGB@, 0.18); }
QFrame#pillBar QToolButton#pillBarButton[active="true"] { background: rgba(@ACCENT_RGB@, 0.22); }
QFrame#pillBar QToolButton#pillBarButton:disabled { background: transparent; }

/* Buttons: danger, red words, leads to taking something away; quiet, no edge, is beside the point. */
QPushButton[danger="true"] {
  color: @DANGER@;
  background: rgba(@DANGER_RGB@, 0.07);
  border: 1px solid rgba(@DANGER_RGB@, 0.30);
  border-radius: 6px;
  padding: 4px 12px;
  min-height: 16px;
}
QPushButton[danger="true"]:hover {
  background: rgba(@DANGER_RGB@, 0.13);
  border-color: rgba(@DANGER_RGB@, 0.45);
}
QPushButton[danger="true"]:pressed { background: rgba(@DANGER_RGB@, 0.20); }
QPushButton[danger="true"]:disabled {
  color: palette(mid);
  background: rgba(@SHADOW_RGB@, 0.04);
  border-color: rgba(@SHADOW_RGB@, 0.10);
}
QPushButton[quiet="true"] {
  color: rgb(@ACCENT_RGB@);
  background: transparent;
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 4px 10px;
  min-height: 16px;
}
QPushButton[quiet="true"]:hover { background: rgba(@ACCENT_RGB@, 0.08); }
QPushButton[quiet="true"]:pressed { background: rgba(@ACCENT_RGB@, 0.16); }
QPushButton[quiet="true"]:disabled { color: palette(mid); }

/* widgets.tool_card.ToolCard: the accent marks it under the pointer and with the focus. */
QPushButton#toolCard {
  background: palette(base);
  border: 1px solid rgba(@SHADOW_RGB@, 0.12);
  border-radius: 10px;
  padding: 0px;
  text-align: left;
}
QPushButton#toolCard:hover, QPushButton#toolCard:focus { border: 1px solid rgba(@ACCENT_RGB@, 0.75); }
QPushButton#toolCard:pressed { background: rgba(@ACCENT_RGB@, 0.10); }
QPushButton#toolCard:disabled { background: rgba(@SHADOW_RGB@, 0.03); }
QLabel#toolCardTitle { font-weight: 600; }
QPushButton#toolCard[lead="true"] { background: rgba(@ACCENT_RGB@, 0.07); border: 1px solid rgba(@ACCENT_RGB@, 0.45); }
QPushButton#toolCard[lead="true"]:hover, QPushButton#toolCard[lead="true"]:focus {
  border: 1px solid rgba(@ACCENT_RGB@, 0.9);
}
QPushButton#toolCard[danger="true"]:hover, QPushButton#toolCard[danger="true"]:focus {
  border: 1px solid rgba(@DANGER_RGB@, 0.75);
}
QPushButton#toolCard[danger="true"]:pressed { background: rgba(@DANGER_RGB@, 0.10); }
QPushButton#toolCard[danger="true"] QLabel#toolCardTitle { color: @DANGER@; }

/* widgets.nav_bar.NavigationBar.set_badge */
QLabel#navBadge {
  font-size: 11px;
  font-weight: 600;
  min-width: 14px;
  padding: 0px 5px;
  border-radius: 8px;
}
QLabel#navBadge[tone="done"] { color: @DONE@; background: transparent; }
QLabel#navBadge[tone="todo"] { color: @TODO@; background: rgba(@TODO_RGB@, 0.16); }

/* widgets.data_table.data_table */
QTableView#dataTable { alternate-background-color: rgba(@SHADOW_RGB@, 0.035); }
"""
