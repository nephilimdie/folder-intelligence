"""Riquadro della chat a pannelli: angoli arrotondati e bordo tenue; quando è attivo (selezionato)
bordo pieno nel colore d'accento. Titolo a sinistra, un carattere di respiro ai lati del contenuto.

Con il mouse: clic sul titolo per ridurlo (resta solo la cornice) o riaprirlo, pulsanti a destra sul
bordo (es. ✕ per chiudere, ⏸ per mettere in pausa).
"""

from __future__ import annotations

from typing import Any, Callable

from prompt_toolkit.filters import Condition
from prompt_toolkit.formatted_text import AnyFormattedText, to_formatted_text
from prompt_toolkit.layout import ConditionalContainer, HSplit, VSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.layout.dimension import Dimension as D
from prompt_toolkit.mouse_events import MouseEventType

SOFT = {"tl": "╭", "tr": "╮", "bl": "╰", "br": "╯", "h": "─", "v": "│"}
ACTIVE = {"tl": "┏", "tr": "┓", "bl": "┗", "br": "┛", "h": "━", "v": "┃"}
OPEN, CLOSED = "▾", "▸"

Button = tuple[Callable[[], str], Callable[[], None]]   # (etichetta, azione al clic)


def clickable(action: Callable[[], None]) -> Callable[[Any], Any]:
    """Gestore per un frammento di testo: l'azione parte al rilascio del tasto del mouse."""
    def handler(event) -> Any:
        if event.event_type != MouseEventType.MOUSE_UP:
            return NotImplemented
        action()
        return None
    return handler


class SoftFrame:
    def __init__(self, body: Any, title: Callable[[], AnyFormattedText] | AnyFormattedText = "",
                 active: Callable[[], bool] = lambda: False, collapsible: bool = False,
                 buttons: list[Button] | None = None) -> None:
        self.body = body
        self.title = title
        self.active = active
        self.collapsible = collapsible
        self.collapsed = False
        self.buttons = buttons or []

        def char(key: str) -> Callable[[], str]:
            return lambda: (ACTIVE if self.active() else SOFT)[key]

        def border_style() -> str:
            return "class:frame.active" if self.active() else "class:frame.soft"

        def edge(key: str, **kw: Any) -> Window:
            return Window(char=char(key), style=border_style, **kw)

        title_bar = Window(FormattedTextControl(self._title_fragments), height=1, dont_extend_width=True,
                           style=border_style)
        button_bar = Window(FormattedTextControl(self._button_fragments), height=1, dont_extend_width=True,
                            style=border_style)
        top = VSplit([edge("tl", width=1, height=1), edge("h", width=1, height=1), title_bar,
                      edge("h", height=1), button_bar, edge("tr", width=1, height=1)], height=1)
        middle = VSplit([edge("v", width=1), Window(width=1), body, Window(width=1), edge("v", width=1)])
        bottom = VSplit([edge("bl", width=1, height=1), edge("h", height=1), edge("br", width=1, height=1)],
                        height=1)
        self.container = HSplit([top, ConditionalContainer(middle, filter=Condition(lambda: not self.collapsed)),
                                 bottom], width=D(weight=1))

    def toggle(self) -> None:
        self.collapsed = not self.collapsed

    def _title_fragments(self):
        title = self.title() if callable(self.title) else self.title
        if not title and not self.collapsible:
            return []
        style = "class:frame.title.active" if self.active() else "class:frame.title"
        out: list[tuple[Any, ...]] = [("", " ")]
        if self.collapsible:
            out.append((style, (CLOSED if self.collapsed else OPEN) + " "))
        out += [(f"{style} {frag[0]}".strip(), frag[1]) for frag in to_formatted_text(title or "")] + [("", " ")]
        if self.collapsible:   # tutto il titolo è il pulsante per ridurre / riaprire
            toggle = clickable(self.toggle)
            out = [(frag[0], frag[1], toggle) for frag in out]
        return out

    def _button_fragments(self):
        out: list[tuple[Any, ...]] = []
        for label, action in self.buttons:
            text = label()
            if text:
                out += [("class:frame.button", f" {text} ", clickable(action))]
        return out

    def __pt_container__(self):
        return self.container
