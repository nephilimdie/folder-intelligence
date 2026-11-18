from .. import settings
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request


class SettingsCommand(Command):
    name = "settings"
    group = "sistema"
    needs_folder = False
    description = N_("settings_cmd.opens_settings_folders_index_background_when")
    examples = (N_("common.settings"), N_("settings_cmd.index_documents_automatically"))
    keywords = vocab.words("settings.keywords")
    priority = 14

    def match(self, req: Request):
        if not req.has(*self.keywords):
            return None
        if req.paths:
            return {}
        # "indicizza Documents in automatico": il nome di una cartella nota basta anche da solo
        from pathlib import Path

        from ..intents import HOME_ALIASES

        for word in req.words:
            real = HOME_ALIASES.get(word)
            if real and (Path.home() / real).is_dir():
                return {"path": Path.home() / real}
        return {}

    async def run(self, ctx, intent: Intent) -> str:
        s = settings.load()
        added = None
        # "indicizza Documents in automatico": aggiunge la cartella alle sorvegliate
        if intent.path is not None and intent.path.expanduser().is_dir():
            s = settings.add_folder(intent.path)
            added = str(intent.path.expanduser().resolve())
        lines = []
        if added:
            lines.append(_("settings_cmd.will_indexed_automatically_background", path=added))
            if not s.background_enabled:
                lines.append(_("settings_cmd.turn_index_background_settings_folder_intelligence"))
        lines.append(_("settings_cmd.settings_watched_folders_background_idle_minutes",
                       n=len(s.watched_folders), state=_("common.active") if s.background_enabled else _("settings_cmd.off"),
                       idle=s.idle_minutes))
        return CommandResult("\n".join(lines), {"open_settings": True, "settings": s.to_dict(), "added": added})
