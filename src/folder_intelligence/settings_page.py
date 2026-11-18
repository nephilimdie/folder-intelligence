"""Pagina "Impostazioni" della chat a pannelli (finestra sopra la conversazione).

↑/↓ sceglie · Invio/spazio cambia il valore · a aggiunge una cartella · d la toglie · Esc chiude.
Ogni modifica si salva subito (settings.enc, cifrato).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

from prompt_toolkit.filters import Condition
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import ConditionalContainer, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.widgets import TextArea

from .soft_frame import SoftFrame

from . import completion, settings
from .settings_models import model_rows
from .i18n import N_, _, set_language

if TYPE_CHECKING:
    from .tui import ChatTUI

LOAD_LABELS = {"low": N_("settings_page.only_when_mac_isnt_doing"), "medium": N_("settings_page.even_if_mac_bit_busy"),
               "any": N_("settings_page.always_dont_check_load")}
LANG_LABELS = {"auto": N_("settings_page.same_macos"), "it": "italiano", "en": "English"}
MCP_LABELS = {"sealed": N_("settings_page.inventory_only_sealed"), "summary": N_("settings_page.cleaned_summaries_summary"),
              "off": N_("settings_page.nothing_off")}


def _cycle(values: tuple, current: Any) -> Any:
    values = tuple(values)
    return values[(values.index(current) + 1) % len(values)] if current in values else values[0]


class SettingsPage:
    def __init__(self, tui: "ChatTUI") -> None:
        self.tui = tui
        self.selected = 0
        self.message = ""
        self.adding = False

        kb = KeyBindings()

        @kb.add("up")
        def _up(e) -> None:
            self.selected = max(0, self.selected - 1)

        @kb.add("down")
        def _down(e) -> None:
            self.selected = min(len(self.rows()) - 1, self.selected + 1)

        @kb.add("enter")
        @kb.add("space")
        def _activate(e) -> None:
            self.activate()

        @kb.add("a")
        def _add(e) -> None:
            self.start_adding()

        @kb.add("d")
        @kb.add("delete")
        @kb.add("backspace")
        def _remove(e) -> None:
            row = self.rows()[self.selected]
            if row["kind"] == "folder":
                self.remove_folder(row["value"])

        @kb.add("escape", eager=True)
        @kb.add("q")
        def _close(e) -> None:
            self.tui.close_settings()

        self.control = FormattedTextControl(self.render, focusable=True, key_bindings=kb, show_cursor=False)
        self.path_input = TextArea(
            height=1, prompt=_("settings_page.folder_watch"), multiline=False,
            completer=completion.prompt_toolkit_completer(lambda: self.tui.assistant.directory),
            complete_while_typing=True, accept_handler=self._accept_folder)
        adding = Condition(lambda: self.adding)
        self.container = SoftFrame(HSplit([Window(self.control, wrap_lines=True),
                                           ConditionalContainer(self.path_input, filter=adding)]),
                                   title=lambda: _("settings_page.settings"), active=lambda: True)

    # ------------------------------------------------------------------ righe
    def rows(self) -> list[dict[str, Any]]:
        s = settings.load()
        rows: list[dict[str, Any]] = [
            {"kind": "section", "label": _("common.automatic_indexing")},
            {"kind": "toggle", "key": "background_enabled", "label": _("settings_page.index_background"),
             "value": _("settings_page.text") if s.background_enabled else _("settings_page.off"), "act": self.toggle_background},
        ]
        rows += [{"kind": "folder", "label": "  📁 " + _short(f), "value": f} for f in s.watched_folders]
        rows.append({"kind": "action", "label": "  " + _("settings_page.add_folder"), "act": self.start_adding})
        rows += [
            {"kind": "choice", "label": _("settings_page.whenve_left_idle"),
             "value": _("settings_page.minutes", n=s.idle_minutes),
             "act": lambda: self.set(idle_minutes=_cycle(settings.IDLE_CHOICES, s.idle_minutes))},
            {"kind": "choice", "label": _("settings_page.only_when_plugged"),
             "value": _("settings_page.yes") if s.require_ac_power else _("settings_page.no"),
             "act": lambda: self.set(require_ac_power=not s.require_ac_power)},
            {"kind": "choice", "label": _("settings_page.mac_load"), "value": _(LOAD_LABELS[s.max_system_load]),
             "act": lambda: self.set(max_system_load=_cycle(settings.LOAD_CHOICES, s.max_system_load))},
        ]
        rows += model_rows(self)
        rows += [
            {"kind": "section", "label": _("settings_page.integrations")},
            {"kind": "choice", "label": _("settings_page.calendar_events"),
             "value": _("settings_page.no") if s.calendar.lower() == "off" else s.calendar,
             "act": lambda: self.set(calendar="off" if s.calendar.lower() != "off" else "folderIntelligence")},
            {"kind": "choice", "label": _("settings_page.language"), "value": _(LANG_LABELS[s.language]),
             "act": lambda: self.set_language(_cycle(settings.LANG_CHOICES, s.language))},
            {"kind": "choice", "label": _("settings_page.shared_mcp_memory"), "value": _(MCP_LABELS[s.mcp_mode]),
             "act": lambda: self.set_mcp(_cycle(settings.MCP_CHOICES, s.mcp_mode))},
            {"kind": "section", "label": _("settings_page.search_results")},
            {"kind": "choice", "label": _("settings_page.put_them_finder"), "value": _(DEST_LABELS[s.results_destination]),
             "act": lambda: self.set(results_destination=_cycle(settings.DESTINATION_CHOICES,
                                                                 s.results_destination))},
            {"kind": "choice", "label": _("settings_page.folder_aliases"), "value": _short(s.aliases_folder),
             "act": self.choose_aliases_folder},
        ]
        return rows

    def _selectable(self) -> list[int]:
        return [i for i, r in enumerate(self.rows()) if r["kind"] != "section"]

    def render(self) -> FormattedText:
        rows = self.rows()
        sel = self._selectable()
        if self.selected not in sel:
            self.selected = min(sel, key=lambda i: abs(i - self.selected))
        width = max(30, self.tui._win_width(self.tui.output, 70) - 8)
        label_w = min(38, max(len(r["label"]) for r in rows if r["kind"] != "section"))
        out: list[tuple[str, str]] = []
        for i, r in enumerate(rows):
            if r["kind"] == "section":
                out.append(("class:heading", ("\n" if i else "") + r["label"] + "\n"))
                continue
            chosen = i == self.selected
            mark = "❯ " if chosen else "  "
            value = r.get("value", "") if r["kind"] != "folder" else ""
            line = f"{mark}{r['label']:<{label_w}}  {value}"[:width]
            out.append(("class:sel" if chosen else "", line + "\n"))
        out.append(("class:muted", "\n" + _("settings_page.choose_enter_change_add_folderd")))
        if self.message:
            out.append(("class:warn", "\n" + self.message))
        return FormattedText(out)

    # ------------------------------------------------------------------ azioni
    def activate(self) -> None:
        row = self.rows()[self.selected]
        act: Callable | None = row.get("act")
        if act:
            act()
        elif row["kind"] == "folder":
            self.message = _("settings_page.pressd_stop_watching_folder")

    def set(self, **changes: Any) -> None:
        settings.update(**changes)
        self.message = _("settings_page.saved")

    def set_model(self, model: str) -> None:
        self.set(index_model=model)
        self.tui.assistant.intelligence.index_model = model

    def set_language(self, code: str) -> None:
        self.set(language=code)
        set_language(None if code == "auto" else code)
        self.message = _("settings_page.saved_some_texts_change_next_start")

    def set_mcp(self, mode: str) -> None:
        self.set(mcp_mode=mode)
        self.tui.assistant.mcp.mode = mode

    def toggle_background(self) -> None:
        from . import background

        s = settings.load()
        try:
            if s.background_enabled:
                background.uninstall()
                settings.update(background_enabled=False)
                self.message = _("settings_page.background_service_turned_off")
            else:
                background.install()
                settings.update(background_enabled=True)
                self.message = (_("settings_page.service_works_when_mac_idle") if s.watched_folders
                                else _("settings_page.service_add_folders_index_meanwhile_completes"))
        except Exception as e:  # noqa: BLE001
            self.message = _("common.failed", error=e)

    def start_adding(self) -> None:
        """Finestra nativa di macOS per scegliere la cartella (parte dalla home);
        se non è disponibile, campo di testo con completamento dei percorsi."""
        import asyncio

        async def pick() -> None:
            folder = await asyncio.to_thread(choose_folder, _("settings_page.choose_folder_index_automatically"))
            if folder is _UNAVAILABLE:
                self.adding = True
                self.path_input.text = ""
                self.tui.app.layout.focus(self.path_input)
            elif folder:
                self._add(folder)
            self.tui._invalidate()

        self.message = _("settings_page.choose_folder_finder_window")
        asyncio.ensure_future(pick())

    def choose_aliases_folder(self) -> None:
        import asyncio

        async def pick() -> None:
            folder = await asyncio.to_thread(choose_folder, _("settings_page.where_create_folders_result_aliases"))
            if folder and folder is not _UNAVAILABLE:
                self.set(aliases_folder=folder)
            self.tui._invalidate()

        asyncio.ensure_future(pick())

    def cancel_adding(self) -> None:
        self.adding = False
        self.tui.app.layout.focus(self.control)

    def _accept_folder(self, buff) -> bool:
        from .completion import unescape_path

        raw = unescape_path(buff.text.strip())
        self.adding = False
        self.tui.app.layout.focus(self.control)
        if raw:
            self._add(raw)
        return False

    def _add(self, raw: str) -> None:
        try:
            s = settings.add_folder(raw)
        except NotADirectoryError:
            self.message = _("settings_page.folder_does_not_exist", path=raw)
            return
        self.message = (_("settings_page.added_will_indexed_background_when_mac")
                        if s.background_enabled else
                        _("settings_page.added_turn_index_background_so_gets"))

    def remove_folder(self, folder: str) -> None:
        settings.remove_folder(folder)
        self.message = _("settings_page.folder_removed_what_already_indexed_stays")


DEST_LABELS = {"tag": N_("common.finder_tag"), "aliases": N_("common.folder_aliases")}
_UNAVAILABLE = object()


def choose_folder(prompt: str, start: str | None = None):
    """Finestra "Scegli cartella" di macOS. Restituisce il percorso, None se annullata,
    _UNAVAILABLE se la finestra non si può aprire (non macOS, osascript assente…)."""
    import subprocess
    import sys
    from pathlib import Path

    if sys.platform != "darwin":
        return _UNAVAILABLE
    start = start or str(Path.home())
    script = ('on run argv\n'
              '  set f to choose folder with prompt (item 1 of argv) default location (POSIX file (item 2 of argv))\n'
              '  return POSIX path of f\n'
              'end run')
    try:
        r = subprocess.run(["osascript", "-e", script, prompt, start], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError):
        return _UNAVAILABLE
    if r.returncode != 0:
        return None if "-128" in r.stderr else _UNAVAILABLE  # -128 = annullata dall'utente
    return r.stdout.strip().rstrip("/") or None


def _short(path: str) -> str:
    from .tui import short_path

    return short_path(path, 48)
