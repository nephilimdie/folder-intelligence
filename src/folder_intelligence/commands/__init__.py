"""Comandi (skill) della chat: un file = un comando. Vedi base.py per crearne di nuovi."""

from __future__ import annotations

import re
from pathlib import Path

from ..i18n import N_, _
from ..intents import Intent, extract_paths, normalize
from .base import Command, CommandResult, Request

_REGISTRY: "CommandRegistry | None" = None


class CommandRegistry:
    def __init__(self, commands: list[Command]) -> None:
        self.commands = sorted(commands, key=lambda c: (c.priority, c.name))
        self.by_name = {c.name: c for c in self.commands}

    def get(self, name: str) -> Command | None:
        return self.by_name.get(name)

    def parse(self, text: str, home: Path | None = None) -> Intent:
        norm = normalize(text)
        req = Request(text=text, norm=norm, words=set(re.findall(r"\w+", norm)),
                      paths=extract_paths(text, home))
        if not norm:
            return Intent("unknown")
        for cmd in self.commands:
            args = cmd.match(req)
            if args is None:
                continue
            path = args.pop("path") if "path" in args else (req.paths[0] if req.paths else None)
            target = args.pop("target") if "target" in args else (req.paths[1] if len(req.paths) > 1 else None)
            return Intent(cmd.name, path=path, target=target, args=args)
        return Intent("unknown", path=req.paths[0] if req.paths else None)

    GROUP_TITLES = {"analisi": N_("commands.analysis"), "ricerca": N_("commands.content_search"),
                    "organizzazione": N_("commands.cleanup_organization"), "memoria": N_("commands.memory"),
                    "sistema": N_("commands.system"), "altro": N_("commands.other")}

    QUICK = (N_("common.find_duplicates"), N_("common.find_similar_photos"), N_("common.index_folder"),
             N_("common.search_receipt_hotel_rome"), N_("common.remind_me_pay_rent_friday_10"),
             N_("common.undo_last_operation"))

    def quick_help(self) -> str:
        """Le 6 richieste più utili, una per riga; il resto con 'aiuto completo'."""
        lines = [_("commands.write_wayd_talk_even_several")]
        lines += [f'  "{_(q)}"' for q in self.QUICK]
        lines.append("")
        lines.append(_("commands.all_commands_help_all_ctrlt"))
        return "\n".join(lines)

    def help_text(self) -> str:
        lines = [_("commands.here_what_can_do_write_natural"),
                 _("commands.index_documents_then_find_similar_documents")]
        order = list(self.GROUP_TITLES)
        visible = [c for c in self.commands if not c.hidden and c.examples]
        for group in sorted({c.group for c in visible}, key=lambda g: order.index(g) if g in order else 99):
            lines.append(f"\n{_(self.GROUP_TITLES.get(group, group))}")
            for c in (c for c in visible if c.group == group):
                lines.append(f"  • {_(c.description)}")
                lines.append("      " + "  ·  ".join(f'"{_(e)}"' for e in c.examples[:2]))
        lines.append("\n" + _("commands.tab_completes_folders_commands_previous_commands"))
        return "\n".join(lines)


def registry(reload: bool = False) -> CommandRegistry:
    global _REGISTRY
    if _REGISTRY is None or reload:
        from ..plugins import load

        _REGISTRY = CommandRegistry(load(__name__, Command, user_dir="commands"))
    return _REGISTRY


__all__ = ["Command", "CommandResult", "Request", "CommandRegistry", "registry"]
