"""The drawings no system set has; a program adds its own to these dictionaries (``MAC_DRAWINGS.update(...)``)."""
from __future__ import annotations

#: Whole SVG documents in {ink}, for styles.icons.drawn_symbol.
MAC_DRAWINGS: dict[str, str] = {
    "import": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"31.5 5.5 116 116\"><g fill=\"none\" stroke=\"{ink}\" stroke-width=\"6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M77 37H69a12 12 0 0 0-12 12V80a12 12 0 0 0 12 12H110a12 12 0 0 0 12-12V49a12 12 0 0 0-12-12H102\"/><path d=\"M89.5 17V69M75 55l14.5 14.5L104 55\"/></g></svg>",
    "plus": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 116 116\"><path d=\"M58 24V92M24 58H92\" stroke=\"{ink}\" stroke-width=\"7\" stroke-linecap=\"round\"/></svg>",
    "minus": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 116 116\"><path d=\"M24 58H92\" stroke=\"{ink}\" stroke-width=\"7\" stroke-linecap=\"round\"/></svg>",
    "more": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 116 116\"><circle cx=\"58\" cy=\"58\" r=\"42\" fill=\"none\" stroke=\"{ink}\" stroke-width=\"6\"/><g fill=\"{ink}\"><circle cx=\"39\" cy=\"58\" r=\"5\"/><circle cx=\"58\" cy=\"58\" r=\"5\"/><circle cx=\"77\" cy=\"58\" r=\"5\"/></g></svg>"
}

#: Outlines on the SF Symbols baseline, for styles.icons.badged_symbol.
MAC_SYMBOLS: dict[str, str] = {}

#: An action's own drawing, by its id: the body of a 24 x 24 SVG, stroked.
ACTIONS: dict[str, str] = {}
