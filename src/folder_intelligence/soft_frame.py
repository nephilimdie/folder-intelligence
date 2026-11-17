"""Riquadro della chat a pannelli: angoli arrotondati e bordo tenue; quando è attivo (selezionato)
bordo pieno nel colore d'accento. Titolo a sinistra, un carattere di respiro ai lati del contenuto."""

from __future__ import annotations

from typing import Any, Callable

from prompt_toolkit.formatted_text import AnyFormattedText, to_formatted_text
from prompt_toolkit.layout import HSplit, VSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.layout.dimension import Dimension as D

SOFT = {"tl": "╭", "tr": "╮", "bl": "╰", "br": "╯", "h": "─", "v": "│"}
ACTIVE = {"tl": "┏", "tr": "┓", "bl": "┗", "br": "┛", "h": "━", "v": "┃"}


class SoftFrame:
    def __init__(self, body: Any, title: Callable[[], AnyFormattedText] | AnyFormattedText = "",
                 active: Callable[[], bool] = lambda: False) -> None:
        self.body = body
        self.title = title
        self.active = active

        def char(key: str) -> Callable[[], str]:
            return lambda: (ACTIVE if self.active() else SOFT)[key]

        def border_style() -> str:
            return "class:frame.active" if self.active() else "class:frame.soft"

        def edge(key: str, **kw: Any) -> Window:
            return Window(char=char(key), style=border_style, **kw)

        title_bar = Window(FormattedTextControl(self._title_fragments), height=1, dont_extend_width=True,
                           style=border_style)
        top = VSplit([edge("tl", width=1, height=1), edge("h", width=1, height=1), title_bar,
                      edge("h", height=1), edge("tr", width=1, height=1)], height=1)
        middle = VSplit([edge("v", width=1), Window(width=1), body, Window(width=1), edge("v", width=1)])
        bottom = VSplit([edge("bl", width=1, height=1), edge("h", height=1), edge("br", width=1, height=1)],
                        height=1)
        self.container = HSplit([top, middle, bottom], width=D(weight=1))

    def _title_fragments(self):
        title = self.title() if callable(self.title) else self.title
        if not title:
            return []
        style = "class:frame.title.active" if self.active() else "class:frame.title"
        return [("", " ")] + [(f"{style} {s}".strip(), t) for s, t in to_formatted_text(title)] + [("", " ")]

    def __pt_container__(self):
        return self.container
