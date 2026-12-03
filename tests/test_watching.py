"""Modifiche ai file anche ad app chiusa: registro di macOS (FSEvents) + segnalibro cifrato."""

import asyncio
import sys
import time

import pytest

from folder_intelligence import settings
from folder_intelligence.index import Index
from folder_intelligence.intelligence import DocumentIntelligence
from folder_intelligence.watching import (ChangeJournal, ChangeKind, ChangeTracker, FolderChange, FsEventsJournal,
                                          JournalRepository)


def engine():
    return DocumentIntelligence(None, index=Index(), use_vision=False)


@pytest.mark.skipif(sys.platform != "darwin", reason="FSEvents solo su macOS")
def test_changes_made_while_the_app_was_closed_reach_the_index(tmp_path):
    folder = tmp_path / "Archivio"
    folder.mkdir()
    (folder / "vecchio.txt").write_text("contratto vecchio")
    (folder / "da_cancellare.txt").write_text("da cancellare")
    settings.add_folder(folder)
    di = engine()
    asyncio.run(di.analyze_many(list(folder.iterdir()), deep=False))
    tracker = ChangeTracker(di, FsEventsJournal(), JournalRepository(tmp_path / "watch.enc"))
    assert asyncio.run(tracker.catch_up()).first_run  # primo giro: si mette il segnalibro
    # "app chiusa": modifiche fatte da fuori (Finder, altre app)
    (folder / "nuovo.txt").write_text("fattura nuova")
    (folder / "da_cancellare.txt").unlink()
    (folder / "Sotto").mkdir()
    (folder / "Sotto" / "ricevuta.txt").write_text("ricevuta")
    time.sleep(1.5)   # macOS registra gli eventi con un piccolo ritardo
    # "app riaperta": un nuovo tracker riparte dal segnalibro salvato
    report = asyncio.run(ChangeTracker(di, FsEventsJournal(), JournalRepository(tmp_path / "watch.enc")).catch_up())
    assert report.updated >= 2 and report.removed == 1
    assert di.index.get(folder / "nuovo.txt") is not None and di.index.get(folder / "Sotto" / "ricevuta.txt")
    assert di.index.get(folder / "da_cancellare.txt") is None


class FakeJournal(ChangeJournal):
    def __init__(self, changes):
        self.changes, self.asked = changes, []

    def available(self):
        return True

    def current_id(self):
        return 100

    def changes_since(self, roots, since):
        self.asked.append((roots, since))
        return self.changes


def test_new_roots_are_read_once_and_hidden_files_are_ignored(tmp_path):
    a, b = tmp_path / "A", tmp_path / "B"
    for folder in (a, b):
        folder.mkdir()
        (folder / "doc.txt").write_text("documento")
    (a / ".nascosto.txt").write_text("x")
    settings.add_folder(a)
    di = engine()
    repo = JournalRepository(tmp_path / "watch.enc")
    repo.save(50, [a])
    settings.add_folder(b)   # cartella aggiunta dopo: i suoi file esistenti vanno letti una volta
    journal = FakeJournal([FolderChange(a / ".nascosto.txt", ChangeKind.UPDATED)])
    report = asyncio.run(ChangeTracker(di, journal, repo).catch_up())
    assert journal.asked[0][1] == 50 and str(b) in report.rescanned
    assert di.index.get(b / "doc.txt") is not None and di.index.get(a / ".nascosto.txt") is None
    assert repo.last_id() == 100 and repo.known_roots() == {str(a), str(b)}


def test_lost_history_rescans_the_folder(tmp_path):
    folder = tmp_path / "C"
    folder.mkdir()
    (folder / "x.txt").write_text("contenuto")
    settings.add_folder(folder)
    repo = JournalRepository(tmp_path / "watch.enc")
    repo.save(1, [folder])
    di = engine()
    report = asyncio.run(ChangeTracker(di, FakeJournal([FolderChange(folder, ChangeKind.RESCAN, True)]), repo).catch_up())
    assert report.rescanned == [str(folder)] and di.index.get(folder / "x.txt") is not None


def test_moved_or_renamed_files_reuse_their_analysis(tmp_path):
    a, b = tmp_path / "A", tmp_path / "B"
    a.mkdir(), b.mkdir()
    (a / "scan001.txt").write_text("contratto di affitto via Roma")
    (a / "copia.txt").write_text("contratto di affitto via Roma")
    di = engine()
    asyncio.run(di.analyze_many([a / "scan001.txt"], deep=False))
    (a / "scan001.txt").rename(b / "Contratto affitto.txt")      # spostato e rinominato nel Finder
    stats = asyncio.run(di.analyze_many([b / "Contratto affitto.txt", a / "copia.txt"], deep=False))
    assert stats.skipped_fresh == 1 and stats.analyzed == 1        # la copia (vecchio ancora presente) si legge
    doc = di.index.get(b / "Contratto affitto.txt")
    assert doc and "affitto" in doc["text"] and di.index.get(a / "scan001.txt") is None


def test_index_in_depth_is_understood():
    from folder_intelligence import intents

    assert intents.parse("indicizza la cartella in profondità").args.get("deep")
    assert not intents.parse("indicizza la cartella").args.get("deep")


def test_emails_and_data_files_skip_the_ai_but_get_a_real_title(tmp_path):
    from folder_intelligence.documents.enrichment_policy import EnrichmentPolicy

    mail = tmp_path / "12345.emlx"
    mail.write_bytes(b"321\nFrom: Mario Rossi <mario@example.com>\nSubject: Contestazione disciplinare\n"
                     b"Date: Tue, 5 Jun 2007 01:06:03 +0200\nContent-Type: text/plain; charset=utf-8\n\n"
                     b"Buongiorno, le comunico che...\n")
    data = tmp_path / "export.json"
    data.write_text('{"a": 1}')
    di = engine()
    asyncio.run(di.analyze_many([mail, data], deep=False))
    doc = di.index.get(mail)
    assert doc["title"] == "Contestazione disciplinare" and "Mario Rossi" in doc["description"]
    assert doc["metadata"]["date"] == "2007-06-05" or doc["metadata"].get("date", "").startswith("2007-06")
    assert di.pending_enrichment() == []          # nessuno dei due aspetta l'AI
    assert not EnrichmentPolicy.needs_ai(data) and EnrichmentPolicy.needs_ai(tmp_path / "fattura.pdf")
