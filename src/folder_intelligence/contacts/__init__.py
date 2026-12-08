"""I contatti da tutte le fonti: i Contatti del Mac e quelli importati (es. l'esportazione di Google).

Ogni fonte è una strategia (`ContactSource`); `ContactBook` le unisce senza doppioni. I contatti
importati restano cifrati in `contacts.enc`, come il resto dei dati dell'app."""

from .contact import Contact, normalize_name
from .contact_book import ContactBook
from .contact_source import ContactSource
from .imported_contacts import ImportedContacts
from .vcard_reader import read_vcards

__all__ = ["Contact", "ContactBook", "ContactSource", "ImportedContacts", "normalize_name", "read_vcards"]
