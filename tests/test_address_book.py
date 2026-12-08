"""Riordinare la rubrica: doppioni, contatti da sistemare, importazione di Google; tutto annullabile."""

import pytest

from folder_intelligence.contacts.address_book_service import AddressBookService
from folder_intelligence.contacts.card import Card
from folder_intelligence.contacts.contact_changes import ContactChanges
from folder_intelligence.contacts.duplicate_finder import find_duplicates
from folder_intelligence.contacts.fixes import find_fixes
from folder_intelligence.contacts.ignored_duplicates import IgnoredDuplicates
from folder_intelligence.contacts.phone import phone_key, with_prefix

from fake_address_book import FakeAddressBook

MARIO = Card("a", "Mario", "Rossi", phones=("333 1234567",))
MARIO_AGAIN = Card("b", "Rossi", "Mario", phones=("+39 333 1234567",), emails=("mario@example.com",), has_image=True)
GIULIA = Card("c", "Giulia", "Bianchi", emails=("giulia@example.com",))
GIULIA_WORK = Card("d", "G.", "Bianchi", emails=("GIULIA@example.com",), org="Studio")
MARCO_1, MARCO_2 = Card("e", "Marco"), Card("f", "Marco")


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setenv("FI_HOME", str(tmp_path / "home"))
    book = FakeAddressBook(MARIO, MARIO_AGAIN, GIULIA, GIULIA_WORK, MARCO_1, MARCO_2,
                           Card("g"), Card("h", phones=("02 1234567",)), Card("i", "LUCA", "D'AMICO"))
    return AddressBookService(book, changes=ContactChanges(book, tmp_path / "backups"),
                              ignored=IgnoredDuplicates(tmp_path / "ignored.enc"))


def test_phones_written_differently_are_the_same_number():
    assert phone_key("333 1234567") == phone_key("+39 333-1234567") == phone_key("0039 3331234567")
    assert with_prefix("333 1234567") == "+39 333 1234567" and with_prefix("+44 20 7946") is None
    assert with_prefix("555 0100") is None   # not an Italian number: left alone


def test_doubles_by_number_email_or_full_name_but_not_by_first_name_alone():
    groups = find_duplicates([MARIO, MARIO_AGAIN, GIULIA, GIULIA_WORK, MARCO_1, MARCO_2])
    assert [sorted(g.ids) for g in groups] == [["a", "b"], ["c", "d"]]
    mario = groups[0]
    assert mario.reason == "phone" and mario.merged.id == "b"            # the most complete one stays
    assert mario.merged.phones == ("+39 333 1234567",) and mario.merged.emails == ("mario@example.com",)
    assert groups[1].merged.org == "Studio" and len(groups[1].merged.emails) == 1


def test_fixes_found_for_empty_nameless_shouting_and_prefixless():
    kinds = {(f.kind, f.before.id) for f in find_fixes([MARIO, Card("g"), Card("h", phones=("02 1234567",)),
                                                        Card("i", "LUCA", "D'AMICO")])}
    assert kinds == {("prefix", "a"), ("empty", "g"), ("no_name", "h"), ("prefix", "h"), ("caps", "i")}
    caps = next(f for f in find_fixes([Card("i", "LUCA", "D'AMICO")]) if f.kind == "caps")
    assert caps.after.name == "Luca D'Amico"
    assert not find_fixes([Card("j", "Diego", "it"), Card("k", "ido", "Lapidot"), Card("m", "nefertiti876")])
    assert find_fixes([Card("l", "mario", "rossi")])[0].after.name == "Mario Rossi"


def test_merging_all_doubles_is_one_change_undone_at_once(service):
    from folder_intelligence import audit

    keys = [g.key for g in find_duplicates(service.book.cards())]
    op = service.merge(keys)
    assert len(service.book.cards()) == 7 and len(audit.find_operation(op).moves) == 2
    service.undo(op)
    assert len(service.book.cards()) == 9


def test_a_merge_goes_to_history_and_undo_puts_both_back(service):
    from folder_intelligence import audit

    op = service.merge([find_duplicates(service.book.cards())[0].key])
    names = sorted(c.name for c in service.book.cards())
    assert names.count("Mario Rossi") == 1 and "Rossi Mario" not in names
    assert (service.changes.folder / f"{op}.enc").exists() and any(service.changes.folder.glob("rubrica-*.enc"))
    assert audit.find_operation(op).kind == "contacts_merge"
    assert service.book.absorbed == [("b", ["a"])]           # addresses, birthday… of "a" go to "b" first
    assert service.undo(op) == 2
    names = sorted(c.name for c in service.book.cards())
    assert "Mario Rossi" in names and "Rossi Mario" in names
    assert audit.find_operation(op).status == "undone"


def test_ignored_doubles_are_not_proposed_again(service):
    first = find_duplicates(service.book.cards())[0]
    service.ignore(first.key)
    assert first.key not in {d["key"] for d in service.scan()["duplicates"]}


def test_chosen_fixes_are_applied_and_undone(service):
    op = service.fix(["g", "i", "a"], ["empty", "caps"])          # "a" has nothing of these kinds
    assert "g" not in service.book.items and service.book.items["i"].name == "Luca D'Amico"
    service.undo(op)
    assert service.book.items["i"].name == "LUCA D'AMICO" and "g" in service.book.items   # same ids: in place


def test_a_google_export_completes_who_is_there_and_adds_who_is_not(service, tmp_path):
    vcf = tmp_path / "contacts.vcf"
    vcf.write_text("BEGIN:VCARD\nN:Rossi;Mario;;;\nTEL:3331234567\nTEL:+39 06 555 1234\nEND:VCARD\n"
                   "BEGIN:VCARD\nFN:Anna Neri\nEMAIL:anna@example.com\nEND:VCARD\n"
                   "BEGIN:VCARD\nFN:Giulia Bianchi\nEMAIL:giulia@example.com\nEND:VCARD\n", encoding="utf-8")
    plan = service.import_plan(vcf)
    assert [(s["card"]["name"], s["target"]["id"] if s["target"] else None) for s in plan] == \
        [("Mario Rossi", "a"), ("Anna Neri", None)]                   # Giulia adds nothing: skipped
    op = service.import_file(vcf)
    assert service.book.items["a"].phones == ("333 1234567", "+39 06 555 1234")
    assert service.book.items["a"].name == "Mario Rossi"
    assert any(c.name == "Anna Neri" for c in service.book.cards())
    service.undo(op)
    assert not any(c.name == "Anna Neri" for c in service.book.cards())
    assert [c.phones for c in service.book.cards() if c.name == "Mario Rossi"] == [("333 1234567",)]


def test_a_change_stopped_halfway_is_still_in_history_and_undoable(service):
    from folder_intelligence import audit

    def broken():
        service.book.items["i"] = service.book.items["i"].with_changes(given="Luca")
        raise RuntimeError("contacts not saved")

    with pytest.raises(RuntimeError):
        service.changes.apply("fix", [("LUCA D'AMICO", "Luca D'Amico")], ["i"], broken)
    [op] = [o for o in audit.operations() if o.kind == "contacts_fix"]
    service.undo(op.id)
    assert service.book.items["i"].given == "LUCA"
