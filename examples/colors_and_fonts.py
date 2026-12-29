"""Colours, fonts, lines and markers as matplotlib names them, in an inspector (needs matplotlib)."""
from __future__ import annotations

import _start
from PySide6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget


class Window(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        from libreui.widgets.color_combo import MatplotlibColorCombo
        from libreui.widgets.color_picker import ColorPickerButton
        from libreui.widgets.colormap_combo import ColormapCombo
        from libreui.widgets.edge_style_combo import CapStyleCombo, JoinStyleCombo
        from libreui.widgets.font_combo import MatplotlibFontCombo
        from libreui.widgets.hatch_combo import HatchStyleCombo
        from libreui.widgets.inspector import InspectorCard, InspectorForm
        from libreui.widgets.line_combo import LineStyleCombo
        from libreui.widgets.marker_combo import MarkerStyleCombo

        self.setWindowTitle("Colours, fonts and lines")
        self.resize(420, 600)
        body = QWidget(self)
        body.setProperty("inspectorPage", True)
        column = QVBoxLayout(body)
        self.sample = QLabel("The quick brown fox", body)
        self.sample.setMinimumHeight(70)
        column.addWidget(self.sample)
        card = InspectorCard(body, "Text", "example.text")
        form = InspectorForm(card.card)
        self.text_color = MatplotlibColorCombo(form, include_none=False)
        self.ground = ColorPickerButton(form)
        self.font_family = MatplotlibFontCombo(form, include_none=False)
        form.add_row("Colour", self.text_color)
        form.add_row("Background", self.ground)
        form.add_row("Font", self.font_family)
        card.card.layout().addWidget(form)
        column.addWidget(card)
        lines = InspectorCard(body, "Line", "example.line")
        form = InspectorForm(lines.card)
        self.line, self.marker = LineStyleCombo(form), MarkerStyleCombo(form)
        self.join, self.cap = JoinStyleCombo(form), CapStyleCombo(form)
        self.hatch, self.colormap = HatchStyleCombo(form), ColormapCombo(form)
        for label, combo in (("Line", self.line), ("Marker", self.marker), ("Join", self.join), ("Cap", self.cap),
                             ("Hatch", self.hatch), ("Colormap", self.colormap)):
            form.add_row(label, combo)
        self.line.set_current_linestyle("--")
        self.marker.set_current_marker("o")
        self.colormap.set_current_colormap("viridis")
        lines.card.layout().addWidget(form)
        column.addWidget(lines)
        column.addStretch(1)
        self.setCentralWidget(body)
        self.text_color.set_current_hex("#1f77b4")
        self.ground.set_color("#fff3d6")
        self.text_color.currentIndexChanged.connect(self.show_sample)
        self.ground.colorChanged.connect(self.show_sample)
        self.font_family.fontChanged.connect(self.show_sample)
        self.show_sample()

    def show_sample(self, *_changed) -> None:
        from libreui.widgets.color_picker import qcolor_from_matplotlib

        ground = qcolor_from_matplotlib(self.ground.color())
        self.sample.setStyleSheet(f"color: {self.text_color.current_hex()}; font-size: 20px; padding: 8px;"
                                  f"font-family: '{self.font_family.current_font() or ''}';"
                                  f"background: {ground.name() if ground else 'transparent'};")


if __name__ == "__main__":
    raise SystemExit(_start.run("libreui-colors", Window))
