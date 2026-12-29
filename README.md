# libreui

The look, the controls, the dialogs and the logger of ChartLibre, for any PySide6 program. On a Mac they follow
Apple's SF Symbols app; on Windows, Windows 11; on Linux, Ubuntu. Light and dark. MIT licence.

## Start

```
python3 -m venv .venv.nosync           # ".nosync": iCloud, when it keeps the Desktop, leaves it alone
source .venv.nosync/bin/activate
pip install -e ".[matplotlib,test]"
python examples/gallery.py             # every control in one window
python -m pytest                       # the tests, with no window on the screen
```

In another program's environment (`libreui[matplotlib] @ ...` for the colour, font, line and marker menus too):

```
pip install "libreui @ https://github.com/ArtafasioPippoz/LibreUi/archive/refs/tags/v0.1.0.tar.gz"
```

## The examples

| File | What it shows |
| --- | --- |
| `gallery.py` | LibreUi Gallery: every control, the other examples, the look changed and edited while it runs (on a Mac, a double click on `LibreUi Gallery.command`) |
| `minimal.py` | the smallest program |
| `settings_dialog.py` | a dialog that remembers what was typed, messages and questions |
| `background_and_log.py` | work on another thread, stopped or failed; status bar and log viewer |
| `translated.py` | actions of its own, in Italian |
| `colors_and_fonts.py` | matplotlib's colours, fonts, lines and markers in an inspector |

All but `minimal.py` take `--appearance dark`, `--style fluent_win11` and `--shot picture.png`.

## A program

```python
from PySide6.QtWidgets import QApplication, QMainWindow
import libreui

app = QApplication([])
libreui.setup(app, "MyProgram")        # once, before importing libreui.styles or libreui.widgets

from libreui.widgets.nav_bar import NavPanel
from libreui.widgets.capsule import pill_button

window = QMainWindow()
page = NavPanel(window)
page.add_widget(pill_button(page, "Start", "What it does", lambda: print("started")))
window.setCentralWidget(page)
window.show()
app.exec()
```

`setup` applies the style, opens the log and reads the settings. By default both files are in the user's folder for
the program (`~/Library/Application Support/MyProgram` on a Mac); `settings_file` and `log_dir` put them elsewhere.
`libreui.set_appearance(app, "dark")` changes the look at once and remembers it.

## What there is

| Import from | What |
| --- | --- |
| `styles.style` | `TitledCard`, `CardFrame`, `create_action_button`, `create_menu`, `TidyMenu`, `dress_search_field`, `load_icon`, `polish_dialog`, margins and dialog sizes |
| `styles.themes` | `apply_platform_style`, `available_app_styles`, `APP_APPEARANCES` |
| `styles.icons` | `symbol_icon`, `icon_from_svg_source`, `colored_icon`, `drawn_symbol`, `badged_symbol`, `mac_look`, `theme_is_dark` |
| `widgets.nav_bar` | `NavigationBar` (the rail and its pages), `NavPanel` (a page of titled frames) |
| `widgets.capsule` | `Capsule`, `pill_button`, `bar_button`, `text_button`, `menu_button` |
| `widgets.inspector` | `InspectorPages`, `InspectorCard`, `InspectorForm`, `SegmentedControl` |
| `widgets.sf_widgets` | `SFSidebarRow`, `SFLinkRow`, `SFShareBar`, `PanelCombo`, `PanelCheck`, `mark_list`, `mark_banded` (tables) |
| `widgets.pill_bar` | `PillBar`: a bar of groups that goes to more rows when narrow; `PillBarArea`, `MoreMenu` (the three dots), `SortButton` |
| `widgets.tool_card` | `ToolCard`: a command as a card, with a picture and a line of words; `StepBar`: the steps of a guide |
| `widgets.button_track`, `widgets.search_field` | `ButtonTrack`: any buttons in one track; `FilterSearchField`: its X clears the filters too |
| `widgets.image_view` | `ImageView` (zoom, crop, marks to click), `Histogram` |
| `widgets.data_table` | `data_table`: a table to read and choose from; `square_toggle_icon` |
| `widgets.object_list` | `ObjectList`: a list with + and − under it |
| `widgets.pair_grid`, `widgets.icon_combo` | label and field pairs that reflow; a menu of icons |
| `widgets.color_combo`, `color_picker`, `font_combo` | colours and fonts as matplotlib names them (the `matplotlib` extra) |
| `widgets.line_combo`, `marker_combo`, `hatch_combo`, `edge_style_combo`, `colormap_combo` | matplotlib's line styles, markers (a grid), hatches, joins and caps, colormaps, each with its picture (the same extra) |
| `widgets.style_chooser`, `widgets.path_editor` | `StyleChooser`: a marker or a line from the list, a symbol, a shape, a path drawn by points, a picture, typed; `PathEditor` (the same extra, as the next three) |
| `widgets.path_effect_combo`, `dialogs.path_effect_dialog` | outlines, shadows and glows, shown and built from their parts |
| `widgets.cycler_button`, `dialogs.cycler_editor` | matplotlib's property cycle, edited as a table |
| `widgets.dictionary_editor` | `DictEditorPanel`: a dictionary as a searchable table of properties, each value with the editor of its kind |
| `widgets.mpl_canvas`, `utils.mpl_cursors` | `ChartCanvas`: a matplotlib canvas that redraws once a resize pauses; on macOS, only cursors that do not crash |
| `widgets.growing_text`, `widgets.number_box` | `GrowingText`: a text box as tall as its text; `NumberBox`: any number, shown as it is written |
| `widgets.pick_list` | `PickList`: a drop-down list that is a menu, filled when it opens |
| `widgets.stepper` | `Stepper`: ‹ › in a capsule; `jump_arrow`, `arrow_pill` |
| `widgets.navigation_strip` | `NavigationStrip`: a bar that scrolls when there is no room |
| `widgets.full_screen_lights` | `FullScreenLights`: close and leave, for a Mac window in full screen with a bar of its own |
| `utils.dashes`, `utils.markers`, `utils.svg_path` | what those menus give, as matplotlib draws it: `to_matplotlib(text)` |
| `dialogs.panel_dialog` | `PanelDialog`, `ColumnsDialog`, `SettingsTableDialog` |
| `dialogs.card_dialog` | `CardDialog`: titled frames and a row of buttons |
| `dialogs.style_editor` | `StyleEditorDialog`: a style's sheet edited, tried on the running program, saved |
| `dialogs.log_viewer` | `LogViewerDialog` |
| `logger` | `applogger`, `AppLogger`, `log_events` |
| `utils.messages` | `show_message`, `ask`, `choose`: every message box from one catalogue |
| `utils.dialog_state` | what was typed in a dialog, and where a window was |
| `utils.background` | `run_in_background`: work on another thread, its result on this one |
| `utils.path_effects`, `utils.prop_cycle` | the effects and the cycle as text, read and written |
| `utils.restart` | `restart`: quit and start the program again |
| `utils.screen_fit` | `fit_on_show`: no window larger than its screen |
| `utils.mac_toolbar_line` | `lower_traffic_lights`: the window's lights on the line of its toolbar |
| `utils.qt_plugins` | `ensure_visible_plugins`: Qt's plugins found inside a `.venv` on an iCloud Desktop |

## Actions

A button or a menu item is an action: its words and its icon on each system, given once.

```python
libreui.setup(app, "MyProgram", actions={
    "greet": {"text": "Greet", "description": "Say hello",      # the label and the tooltip
              "SFSymbol": "hand.wave",                          # macOS
              "SegoeFluent": "E76E",                            # Windows
              "ThemeIcon": "face-smile"},                       # Linux
})
```

`create_action_button(parent=box, action_id="greet", action=callback, layout=row)` makes the button. `defaults.json`
has the common ones (`save`, `open`, `delete`, `copy`...); an entry of yours with the same id takes its place.

## Messages

```python
libreui.setup(app, "MyProgram", messages={
    "file.confirm_delete": {"level": "question", "title": "Delete", "text": "Delete “{name}”?"},
})
if ask(self, "file.confirm_delete", name=path.name): ...
```

## The logger

```python
from libreui.logger import applogger

applogger.warning("Only in the log")
applogger.error("Stop here", raise_error=True)     # written, then raised as LoggedError
applogger.set_status_bar(window.statusBar())       # information and louder in the status bar too
```

The file has what is a warning or worse, with the class and method that wrote it, and is kept under a megabyte. Until
`setup` (or `AppLogger.configure(folder)`) nothing is written on the disk. What nothing caught, and Qt's own warnings,
end there too (`log_uncaught=False`: not).

## Translations

`setup(translate=gettext_function)`: every text of the controls, the actions and the messages passes through it.

## A program that has its own settings

`setup` keeps settings and catalogue for you. A program with its own calls `libreui.connect` instead, and applies the
style itself (`styles.themes.apply_platform_style`):

```python
libreui.connect("MyProgram", settings=lambda: my_config, translate=my_gettext, log_dir=folder)
```

`my_config` is anything with `get_section`, `set_section`, `get_constant`, `get_value`, `set_value` and
`user_cache_dir`, as in `libreui/config.py`. With an `MPLSTYLES_DIR` too, the cycle editor offers the colours of the
matplotlib styles in that folder; without, those of matplotlib.

## ChartLibre

These controls were born in [ChartLibre](https://github.com/ArtafasioPippoz/ChartLibre), which uses this package: its
`app.styles`, `app.utils.logger` and the others are these modules under the names they had. The source is here. To
work on both, install this folder in ChartLibre's environment, and a change here is there at the next start:

```
.venv/bin/pip install -e ../LibreUi
```

The style sheets still have rules for ChartLibre's own windows, by object name; they do nothing in another program
that does not use those names.
