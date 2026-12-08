"""La rubrica del Mac, dall'app: cosa c'è da sistemare e farlo quando lo chiedi. Ogni modifica è
copiata prima e si annulla dalla Cronologia; niente cambia da solo."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Awaitable, Callable

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class AddressBookMethods:
    def __init__(self, server: Any) -> None:
        self.server = server
        self._service = None

    def methods(self) -> dict[str, Method]:
        return {"book_scan": self.scan, "book_merge": self.merge, "book_ignore": self.ignore,
                "book_fix": self.fix, "book_photo": self.photo, "book_import_plan": self.import_plan,
                "book_import": self.import_file, "book_export": self.export, "book_backups": self.backups,
                "book_restore_plan": self.restore_plan, "book_restore": self.restore,
                "book_backup_export": self.backup_export}

    @property
    def service(self):
        if self._service is None:
            from ..contacts.address_book_service import AddressBookService
            from ..contacts.mac_address_book import MacAddressBook

            self._service = AddressBookService(MacAddressBook(), getattr(self.server.assistant, "people", None))
        return self._service

    async def _run(self, fn: Callable[..., Any], *args: Any) -> Any:
        from ..threads import run_blocking

        return await run_blocking(fn, *args)

    async def scan(self, _params: dict[str, Any]) -> dict[str, Any]:
        return await self._run(self.service.scan)

    async def merge(self, params: dict[str, Any]) -> dict[str, Any]:
        op = await self._run(self.service.merge, [str(k) for k in params.get("keys", [])])
        return {"operation": op, **(await self.scan({}))}

    async def ignore(self, params: dict[str, Any]) -> dict[str, Any]:
        self.service.ignore(str(params.get("key", "")))
        return await self.scan({})

    async def fix(self, params: dict[str, Any]) -> dict[str, Any]:
        op = await self._run(self.service.fix, [str(i) for i in params.get("ids", [])],
                             [str(k) for k in params.get("kinds", [])])
        return {"operation": op, **(await self.scan({}))}

    async def photo(self, params: dict[str, Any]) -> dict[str, Any]:
        op = await self._run(self.service.set_photo, int(params.get("person", -1)))
        return {"operation": op, **(await self.scan({}))}

    async def import_plan(self, params: dict[str, Any]) -> dict[str, Any]:
        return {"steps": await self._run(self.service.import_plan, self._vcf(params))}

    async def import_file(self, params: dict[str, Any]) -> dict[str, Any]:
        op = await self._run(self.service.import_file, self._vcf(params))
        return {"operation": op, **(await self.scan({}))}

    async def export(self, params: dict[str, Any]) -> dict[str, Any]:
        """La copia di sicurezza che scegli di salvare: un .vcf che Contatti sa rileggere."""
        file = Path(str(params.get("path", ""))).expanduser()
        if file.suffix.lower() != ".vcf":
            raise ValueError("the copy is a .vcf file")
        return {"saved": await self._run(self.service.export, file)}

    async def backups(self, _params: dict[str, Any]) -> dict[str, Any]:
        return {"backups": self.service.backups()}

    async def restore_plan(self, params: dict[str, Any]) -> dict[str, Any]:
        return await self._run(self.service.restore_plan, str(params.get("name", "")))

    async def restore(self, params: dict[str, Any]) -> dict[str, Any]:
        op = await self._run(self.service.restore_backup, str(params.get("name", "")))
        return {"operation": op, **(await self.scan({}))}

    async def backup_export(self, params: dict[str, Any]) -> dict[str, Any]:
        file = Path(str(params.get("path", ""))).expanduser()
        if file.suffix.lower() != ".vcf":
            raise ValueError("the copy is a .vcf file")
        return {"saved": await self._run(self.service.export_backup, str(params.get("name", "")), file)}

    @staticmethod
    def _vcf(params: dict[str, Any]) -> Path:
        file = Path(str(params.get("path", ""))).expanduser()
        if file.suffix.lower() != ".vcf" or not file.is_file():
            raise ValueError("not a .vcf file")
        return file
