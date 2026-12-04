"""Lo storico delle conversazioni sul riordino, dall'app: l'elenco, una conversazione con le sue
proposte, riaprire una proposta vecchia (si rivede prima e dopo, e si applica solo con un sì)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Awaitable, Callable

from .. import organizer

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
FILES_SHOWN = 60


class TalkMethods:
    def __init__(self, organize: Any) -> None:
        self.organize = organize   # OrganizeMethods: le proposte da mostrare passano da lì

    def methods(self) -> dict[str, Method]:
        return {"organize_talks": self.talks, "organize_talk": self.talk, "organize_reopen": self.reopen,
                "organize_talk_delete": self.delete}

    @property
    def repository(self):
        return self.organize.talks

    async def talks(self, params: dict[str, Any]) -> dict[str, Any]:
        return {"talks": self.repository.talks()[: int(params.get("limit", 100))]}

    async def talk(self, params: dict[str, Any]) -> dict[str, Any]:
        """Per `id`, o l'ultima su una cartella (`path`) per riprendere il discorso; null se non c'è."""
        if params.get("path"):
            talk = self.repository.current(Path(str(params["path"])).expanduser().resolve())
        else:
            talk = self.repository.get(str(params.get("id", "")))
        if talk is None:
            return {"talk": None}
        proposals = [{k: v for k, v in p.items() if k != "moves"} | {
                         "moves": len(p["moves"]),
                         # the files it moves (the first ones), to look at them again with their preview
                         "files": [{"src": m["src"], "dst": m["dst"]} for m in p["moves"][:FILES_SHOWN]]}
                     for p in talk["proposals"]]
        return {"talk": {**talk, "proposals": proposals}}

    async def reopen(self, params: dict[str, Any]) -> dict[str, Any]:
        """La proposta com'era, con i file che ci sono ancora dove erano."""
        found = self.repository.proposal(str(params.get("proposal", "")))
        if found is None:
            raise ValueError("proposal not found")
        talk, prop = found
        root = Path(talk["root"])
        if not root.is_dir():
            raise ValueError("folder not found")
        plan = organizer.Plan(kind="organize", root=str(root))
        reserved: set[Path] = set()
        for m in prop["moves"]:
            if Path(m["src"]).is_file():
                dst = organizer.unique_destination(Path(m["dst"]), reserved)
                reserved.add(dst)
                plan.moves.append(organizer.Move(m["src"], str(dst), m.get("reason", "")))
        scan = await self.organize.ctx.get_scan(root, refresh=True)
        proposal = self.organize._proposal(root, "ai", scan.files, plan, everything=scan.files,
                                           reply=prop["reply"], folders=prop["folders"], talk=talk["id"],
                                           proposal_id=prop["id"], gone=len(prop["moves"]) - len(plan.moves))
        self.organize.plan_proposals[proposal["plan"]] = prop["id"]
        return proposal

    async def delete(self, params: dict[str, Any]) -> dict[str, Any]:
        self.repository.delete(str(params.get("id", "")))
        return {"deleted": True}
