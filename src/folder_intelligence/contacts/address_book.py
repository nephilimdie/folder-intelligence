"""La rubrica da riordinare (repository): leggere i contatti, cambiarli, e farne copia vCard per
poter tornare indietro. `MacAddressBook` è quella del Mac; i test ne usano una in memoria."""

from __future__ import annotations

from typing import Protocol

from .card import Card


class AddressBook(Protocol):
    def available(self) -> bool:
        """False se macOS non dà il permesso di leggere i Contatti."""
        ...

    def cards(self) -> list[Card]: ...

    def update(self, card: Card) -> None:
        """Salva nome, telefoni ed email del contatto con questo id."""
        ...

    def add(self, card: Card) -> str:
        """Crea il contatto e ne restituisce l'id."""
        ...

    def delete(self, ids: list[str]) -> None: ...

    def set_image(self, card_id: str, jpeg: bytes) -> None: ...

    def absorb(self, keep_id: str, other_ids: list[str]) -> None:
        """Prima di eliminare dei doppioni: il contatto che resta prende indirizzi, compleanno, siti,
        foto… che ha solo uno degli altri."""
        ...

    def snapshot(self, ids: list[str]) -> bytes:
        """Copia dei contatti indicati (dati, foto, account), per poterli rimettere com'erano."""
        ...

    def snapshot_all(self) -> bytes:
        """La copia completa della rubrica, nello stesso formato di `snapshot`."""
        ...

    def restore(self, snapshot: bytes) -> list[str]:
        """Rimette i contatti di una copia: chi c'è ancora torna com'era, chi è stato eliminato
        viene ricreato nel suo account. Restituisce gli id dei contatti ricreati."""
        ...

    def export_vcard(self) -> bytes:
        """Tutta la rubrica in un file .vcf, da tenere come copia di sicurezza."""
        ...
