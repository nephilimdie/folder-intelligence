"""Contatti da più fonti: i Contatti del Mac e un'esportazione vCard (es. Google Contatti)."""

from folder_intelligence.contacts import Contact, ContactBook, ImportedContacts, read_vcards

GOOGLE_EXPORT = (
    "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Giulia Bianchi\r\nN:Bianchi;Giulia;;;\r\n"
    "EMAIL;TYPE=INTERNET:giulia@example.com\r\nitem1.TEL:+39 333 000\r\nEND:VCARD\r\n"
    "BEGIN:VCARD\r\nVERSION:3.0\r\nN:Lo Presti;Niccolò;;;\r\nUID:abc-123\r\nEND:VCARD\r\n"
    "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Studio Rossi\\, Associati con un nome molto\r\n  lungo\r\nEND:VCARD\r\n"
    "BEGIN:VCARD\r\nVERSION:3.0\r\nEMAIL:solo@example.com\r\nEND:VCARD\r\n"
    "BEGIN:VCARD\r\nVERSION:2.1\r\nFN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:Andr=C3=A9 M=\r\nartin\r\nEND:VCARD\r\n"
)


def test_a_google_export_gives_names_only():
    found = read_vcards(GOOGLE_EXPORT, "contacts.vcf")
    assert [c.name for c in found] == ["Giulia Bianchi", "Niccolò Lo Presti",
                                       "Studio Rossi, Associati con un nome molto lungo", "André Martin"]
    assert found[1].id == "vcard:abc-123" and found[0].id.startswith("vcard:")
    assert all(c.source == "contacts.vcf" for c in found)


def test_imported_contacts_are_kept_encrypted_and_replaced_on_reimport(tmp_path):
    store = ImportedContacts(tmp_path / "contacts.enc")
    vcf = tmp_path / "contacts.vcf"
    vcf.write_text(GOOGLE_EXPORT, encoding="utf-8")
    assert store.import_file(vcf) == 4
    assert b"Giulia" not in (tmp_path / "contacts.enc").read_bytes()
    vcf.write_text("BEGIN:VCARD\nFN:Solo Lei\nEND:VCARD\n", encoding="utf-8")
    store.import_file(vcf)                                    # the same file exported again: replaced
    assert [c.name for c in store.contacts()] == ["Solo Lei"] and store.sources() == {"contacts.vcf": 1}
    store.forget("contacts.vcf")
    assert store.contacts() == []


class Source:
    def __init__(self, *contacts):
        self.items = list(contacts)

    def contacts(self):
        return self.items


def test_the_book_joins_sources_without_doubles_mac_first():
    mac = Source(Contact("Giulia Bianchi", "mac-1", "apple"))
    google = Source(Contact("giulia  bianchi", "vcard:1", "contacts.vcf"), Contact("Marco Verdi", "vcard:2", "contacts.vcf"))
    book = ContactBook([mac, google])
    assert [(c.name, c.id) for c in book.contacts()] == [("Giulia Bianchi", "mac-1"), ("Marco Verdi", "vcard:2")]


def test_the_app_imports_and_removes_a_contacts_file(tmp_path):
    import asyncio
    from types import SimpleNamespace

    import pytest

    from folder_intelligence.app_engine.contacts_methods import ContactsMethods

    forgotten = []
    people = SimpleNamespace(contacts=SimpleNamespace(forget_cache=lambda: forgotten.append(1)))
    methods = ContactsMethods(SimpleNamespace(assistant=SimpleNamespace(people=people)))
    methods.imported = ImportedContacts(tmp_path / "contacts.enc")
    vcf = tmp_path / "google.vcf"
    vcf.write_text(GOOGLE_EXPORT, encoding="utf-8")
    reply = asyncio.run(methods.import_file({"path": str(vcf)}))
    assert reply["found"] == 4 and reply["sources"] == [{"label": "google.vcf", "count": 4}]
    assert {"id", "name", "source"} <= set(reply["contacts"][0]) and forgotten == [1]
    with pytest.raises(ValueError):
        asyncio.run(methods.import_file({"path": str(tmp_path / "notes.txt")}))
    assert asyncio.run(methods.forget({"label": "google.vcf"}))["contacts"] == []
