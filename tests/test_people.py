"""Persone e animali nelle foto: repository cifrato, gruppi, nomi dai Contatti, ricerche, comandi."""

import asyncio
import math

from folder_intelligence import settings
from folder_intelligence.assistant import Assistant
from folder_intelligence.index import Index
from folder_intelligence.memory import create_memory
from folder_intelligence.people import (DetectedFace, FaceBox, PeopleService, PhotoAnalyzer, PhotoFacts, PhotoReading,
                                        SubjectKind, name_cache)
from folder_intelligence.people.contacts_directory import ContactsDirectory
from folder_intelligence.people.face_clusterer import FaceClusterer


def vec(angle):
    """Impronte finte: volti della stessa persona hanno angoli vicini."""
    return (math.cos(angle), math.sin(angle), 0.0)


MARCO, GIULIA = 0.0, 1.5
PHOTOS = {"mare.jpg": [MARCO, GIULIA], "cena.jpg": [MARCO + 0.05, GIULIA - 0.05], "solo.jpg": [MARCO + 0.1],
          "gita.jpg": [GIULIA + 0.02], "festa.jpg": [MARCO, GIULIA + 0.04, MARCO - 0.02]}


class FakeAnalyzer(PhotoAnalyzer):
    with_faces = True

    async def available(self):
        return True

    async def analyze(self, image):
        faces = tuple(DetectedFace(SubjectKind.PERSON, FaceBox(0.1, 0.1, 0.2, 0.2), vec(a))
                      for a in PHOTOS.get(image.name, []))
        animals = ("dog",) if image.name == "cane.jpg" else ()
        facts = PhotoFacts(people=len(faces), faces=len(faces), animals=animals, labels=("beach",))
        return PhotoReading(facts, faces, faces_checked=True)


class FakeContacts(ContactsDirectory):
    def contacts(self):
        return [("Marco Rossi", "id-marco"), ("Giulia Bianchi", "id-giulia"), ("Marco Verdi", "id-mv")]


def library(tmp_path):
    index = Index(tmp_path / "i.enc")
    for name in [*PHOTOS, "cane.jpg"]:
        (tmp_path / name).write_bytes(b"x")
        index.upsert({"path": str(tmp_path / name), "name": name, "ext": ".jpg", "tags": [], "metadata": {}})
    return index, PeopleService(index, FakeAnalyzer(), FakeContacts())


def test_photos_are_grouped_by_person_and_named_from_contacts(tmp_path):
    name_cache.forget()
    index, people = library(tmp_path)
    assert people.pending() == 6
    assert asyncio.run(people.analyze_pending()) == 6 and people.pending() == 0
    groups = people.groups_to_name()
    assert sorted(g.photos for g in groups) == [4, 4]  # Marco in 4 foto, Giulia in 4
    marco = next(g for g in groups if str(tmp_path / "solo.jpg") in people.repository.photos_of(group=g.id))
    giulia = next(g for g in groups if g.id != marco.id)
    person, linked = people.name_group(marco.id, "Marco Rossi")
    assert linked and person.contact == "id-marco"
    person, linked = people.name_group(giulia.id, "giulia")  # nome parziale: un solo contatto lo contiene
    assert person.name == "Giulia Bianchi" and linked
    found, missing = people.find_people(["Marco", "Giulia", "Paolo"])
    assert [p.name for p in found] == ["Marco Rossi", "Giulia Bianchi"] and missing == ["Paolo"]
    together = {p.rsplit("/", 1)[1] for p in people.repository.photos_of([p.id for p in found])}
    assert together == {"mare.jpg", "cena.jpg", "festa.jpg"}
    assert {p.rsplit("/", 1)[1] for p in people.repository.photos_with(min_people=3)} == {"festa.jpg"}
    assert [p.rsplit("/", 1)[1] for p in people.repository.photos_with(animals=("dog",))] == ["cane.jpg"]
    assert "spiaggia" in index.get(tmp_path / "mare.jpg")["tags"]  # scena cercabile in italiano
    assert name_cache.is_known("marco") and name_cache.is_known("giulia bianchi")


def test_new_photos_join_named_groups_and_forget_deletes_everything(tmp_path):
    index, people = library(tmp_path)
    asyncio.run(people.analyze_pending())
    group = people.groups_to_name()[0]
    person, _linked = people.name_group(group.id, "Marco Rossi")
    before = len(people.repository.photos_of([person.id]))
    (tmp_path / "nuova.jpg").write_bytes(b"x")
    first_photo = people.repository.photos_of([person.id])[0].rsplit("/", 1)[1]
    PHOTOS["nuova.jpg"] = [PHOTOS[first_photo][0] + 0.03]  # stessa persona del gruppo con il nome
    index.upsert({"path": str(tmp_path / "nuova.jpg"), "name": "nuova.jpg", "ext": ".jpg", "tags": [], "metadata": {}})
    asyncio.run(people.analyze_pending())
    assert len(people.repository.photos_of([person.id])) == before + 1  # riconosciuta da sola
    assert people.forget_all() > 0 and people.people() == [] and not name_cache.is_known("marco")
    del PHOTOS["nuova.jpg"]


def test_clusterer_keeps_different_people_apart(tmp_path):
    index, people = library(tmp_path)
    asyncio.run(people.analyze_pending())
    assert FaceClusterer(people.repository).run() == 0  # già tutti assegnati
    groups = {g for _f, _v, g in people.repository.vectors((SubjectKind.PERSON,))}
    assert len(groups) == 2


def test_contacts_matching():
    contacts = FakeContacts()
    assert contacts.match("marco rossi") == ("Marco Rossi", "id-marco")
    assert contacts.match("Marco") is None  # due Marco: ambiguo, si usa il nome scritto
    assert contacts.match("Giulia Bianchii") == ("Giulia Bianchi", "id-giulia")
    assert contacts.match("") is None


def test_chat_flow(tmp_path, monkeypatch):
    name_cache.forget()
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    index, people = library(tmp_path)
    monkeypatch.setattr(a.intelligence, "people", people)
    monkeypatch.setattr(a.intelligence, "index", index)
    people.analyzer.with_faces = False

    async def flow():
        out = await a.handle("chi c'è nelle mie foto?")
        assert "(sì/no)" in out and not settings.load().faces_enabled  # prima spiega e chiede
        await a.handle("sì")
        assert settings.load().faces_enabled and people.enabled
        await people.analyze_pending()
        out = await a.handle("persone nelle foto")
        gid = out.data["groups"][0]["id"]
        out = await a.handle(f"il gruppo {gid} è Marco Rossi")
        assert "Marco Rossi" in out and "contatto" in out  # collegato ai Contatti
        out = await a.handle("foto di Marco")
        assert out.data["open_results"] and len(a.last_results.hits) == 4
        out = await a.handle("foto con almeno 3 persone")
        assert [h.name for h in a.last_results.hits] == ["festa.jpg"]
        out = await a.handle("cancella i dati dei volti")
        assert "(sì/no)" in out
        await a.handle("sì")
        assert people.people() == []

    asyncio.run(flow())


def test_face_box_from_opencv_numbers_can_be_saved():
    """OpenCV restituisce float32: il rettangolo deve diventare JSON lo stesso (bug: nessun volto salvato)."""
    import json

    import numpy as np

    from folder_intelligence.people.face_box import FaceBox

    box = FaceBox(*(np.float32(v) for v in (0.1, 0.2, 0.3, 0.4)))
    assert json.loads(json.dumps(box.to_list())) == [0.1, 0.2, 0.3, 0.4]


def test_reference_photo_and_contact_link(tmp_path):
    """La foto di riferimento si sceglie tra i volti della persona; il contatto scelto nell'app vale."""
    from folder_intelligence.index import Index
    from folder_intelligence.people.face_repository import FaceRepository

    index = Index(tmp_path / "i.db.enc")
    repo = FaceRepository(index)
    with index.conn() as c:
        for i in (1, 2):
            c.execute("INSERT INTO docs(id, path, name, ext) VALUES (?, ?, ?, '.jpg')", (i, f"/f/{i}.jpg", f"{i}.jpg"))
            c.execute("INSERT INTO faces(id, doc, kind, box, cluster) VALUES (?, ?, 'person', ?, 7)",
                      (i, i, "[0.1, 0.1, %s, 0.2]" % (0.4 if i == 1 else 0.2)))
    person = repo.name_group(7, "Marco", SubjectKind.PERSON)
    assert [f for f, _p, _b in repo.person_faces(person.id)] == [1, 2]        # il volto più grande
    assert repo.set_portrait(person.id, 2) and not repo.set_portrait(person.id, 99)
    assert repo.person_faces(person.id)[0][0] == 2                            # ora quello scelto
    repo.link_contact(person.id, "ABC-123", "Marco Rossi")
    assert [(p.name, p.contact) for p in repo.people()] == [("Marco Rossi", "ABC-123")]


def test_a_wrong_photo_leaves_the_person_and_does_not_come_back(tmp_path):
    from folder_intelligence.index import Index
    from folder_intelligence.people.face_clusterer import FaceClusterer
    from folder_intelligence.people.face_repository import FaceRepository

    index = Index(tmp_path / "i.db.enc")
    repo = FaceRepository(index)
    with index.conn() as c:
        for i in (1, 2, 3):
            c.execute("INSERT INTO docs(id, path, name, ext) VALUES (?, ?, ?, '.jpg')", (i, f"/f/{i}.jpg", f"{i}.jpg"))
            c.execute("INSERT INTO faces(id, doc, kind, box, cluster) VALUES (?, ?, 'person', '[0,0,0.2,0.2]', 7)", (i, i))
    person = repo.name_group(7, "Marco", SubjectKind.PERSON)
    assert repo.remove_from_person(person.id, "/f/2.jpg") == 1
    FaceClusterer(repo).run()
    assert sorted(repo.photos_of([person.id])) == ["/f/1.jpg", "/f/3.jpg"]


def test_a_wrong_photo_leaves_an_unnamed_group(tmp_path):
    from folder_intelligence.index import Index
    from folder_intelligence.people.face_repository import FaceRepository

    index = Index(tmp_path / "i.db.enc")
    repo = FaceRepository(index)
    with index.conn() as c:
        for i in (1, 2):
            c.execute("INSERT INTO docs(id, path, name, ext) VALUES (?, ?, ?, '.jpg')", (i, f"/f/{i}.jpg", f"{i}.jpg"))
            c.execute("INSERT INTO faces(id, doc, kind, box, cluster) VALUES (?, ?, 'person', '[0,0,0.2,0.2]', 5)", (i, i))
    assert repo.remove_from_group(5, "/f/1.jpg") == 1
    assert repo.photos_of(group=5) == ["/f/2.jpg"]


def test_face_positions_for_the_preview(tmp_path):
    from folder_intelligence.index import Index
    from folder_intelligence.people.face_repository import FaceRepository

    index = Index(tmp_path / "i.db.enc")
    repo = FaceRepository(index)
    with index.conn() as c:
        c.execute("INSERT INTO docs(id, path, name, ext) VALUES (1, '/f/1.jpg', '1.jpg', '.jpg')")
        c.execute("INSERT INTO faces(id, doc, kind, box, cluster) VALUES (1, 1, 'person', '[0.1, 0.2, 0.3, 0.4]', 4)")
    assert repo.boxes(group=4) == {"/f/1.jpg": [[0.1, 0.2, 0.3, 0.4]]}


def test_an_ignored_face_disappears_and_similar_new_faces_stay_hidden(tmp_path):
    from folder_intelligence.index import Index, pack
    from folder_intelligence.people.face_clusterer import FaceClusterer
    from folder_intelligence.people.face_repository import FaceRepository

    index = Index(tmp_path / "i.db.enc")
    repo = FaceRepository(index)
    with index.conn() as c:
        for i in (1, 2, 3, 4):
            c.execute("INSERT INTO docs(id, path, name, ext) VALUES (?, ?, ?, '.jpg')", (i, f"/f/{i}.jpg", f"{i}.jpg"))
        for i in (1, 2, 3):
            c.execute("INSERT INTO faces(id, doc, kind, box, embedding, cluster) VALUES (?, ?, 'person', '[0,0,.2,.2]', ?, 9)",
                      (i, i, pack([1.0, 0.0, 0.0])))
    assert [g.id for g in repo.groups(unnamed_only=True)] == [9]
    repo.ignore_group(9)
    assert repo.groups(unnamed_only=True) == [] and repo.ignored_count() == 1
    with index.conn() as c:   # una foto nuova con lo stesso volto
        c.execute("INSERT INTO faces(id, doc, kind, box, embedding) VALUES (4, 4, 'person', '[0,0,.2,.2]', ?)",
                  (pack([0.99, 0.05, 0.0]),))
    FaceClusterer(repo).run()
    assert repo.groups(unnamed_only=True) == []          # finisce nel gruppo ignorato
    assert [(g.id, g.photos) for g in repo.ignored_groups()] == [(9, 4)]
    assert repo.restore_ignored(9) == 1 and repo.groups(unnamed_only=True)[0].photos == 4


def test_a_face_moves_to_the_right_person_and_stays_there(tmp_path):
    from folder_intelligence.index import Index
    from folder_intelligence.people.face_clusterer import FaceClusterer
    from folder_intelligence.people.face_repository import FaceRepository

    index = Index(tmp_path / "i.db.enc")
    repo = FaceRepository(index)
    with index.conn() as c:
        for i, cluster in ((1, 3), (2, 3), (3, 8)):
            c.execute("INSERT INTO docs(id, path, name, ext) VALUES (?, ?, ?, '.jpg')", (i, f"/f/{i}.jpg", f"{i}.jpg"))
            c.execute("INSERT INTO faces(id, doc, kind, box, cluster) VALUES (?, ?, 'person', '[0,0,.2,.2]', ?)", (i, i, cluster))
    marco = repo.name_group(3, "Marco", SubjectKind.PERSON)
    anna = repo.name_group(8, "Anna", SubjectKind.PERSON)
    assert repo.assign("/f/2.jpg", anna.id, person=marco.id) == 1
    FaceClusterer(repo).run()
    assert repo.photos_of([marco.id]) == ["/f/1.jpg"]
    assert sorted(repo.photos_of([anna.id])) == ["/f/2.jpg", "/f/3.jpg"]
    luca = repo.person_named("Luca")                       # una persona nuova, dalla foto
    assert repo.assign("/f/1.jpg", luca.id, person=marco.id) == 1 and repo.photos_of([luca.id]) == ["/f/1.jpg"]
