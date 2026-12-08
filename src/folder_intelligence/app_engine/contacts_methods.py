"""I contatti importati, dall'app: quali ci sono (per i suggerimenti mentre dai un nome a un volto),
importare un file .vcf (es. l'esportazione di Google Contatti), toglierne uno."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Awaitable, Callable

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class ContactsMethods:
    def __init__(self, server: Any) -> None:
        from ..contacts import ImportedContacts

        self.server = server
        self.imported = ImportedContacts()

    def methods(self) -> dict[str, Method]:
        return {"contacts_imported": self.list, "contacts_import": self.import_file,
                "contacts_forget": self.forget}

    async def list(self, _params: dict[str, Any]) -> dict[str, Any]:
        return {"contacts": [{"id": c.id, "name": c.name, "source": c.source} for c in self.imported.contacts()],
                "sources": [{"label": k, "count": n} for k, n in self.imported.sources().items()]}

    async def import_file(self, params: dict[str, Any]) -> dict[str, Any]:
        """Lo chiede l'app quando scegli un file: niente si importa da solo."""
        from ..threads import run_blocking

        file = Path(str(params.get("path", ""))).expanduser()
        if file.suffix.lower() != ".vcf" or not file.is_file():
            raise ValueError("not a .vcf file")
        found = await run_blocking(self.imported.import_file, file)
        self._refresh()
        return {"found": found, **(await self.list({}))}

    async def forget(self, params: dict[str, Any]) -> dict[str, Any]:
        self.imported.forget(str(params.get("label", "")))
        self._refresh()
        return await self.list({})

    def _refresh(self) -> None:
        people = getattr(self.server.assistant, "people", None)
        if people is not None:
            people.contacts.forget_cache()
