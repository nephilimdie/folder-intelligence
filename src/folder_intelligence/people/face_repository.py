"""Repository dei volti e delle persone, nelle tabelle dell'indice (quindi cifrati su disco).

I volti sono legati al documento (`docs.id`), così restano giusti anche se la foto viene spostata;
quelli di foto cancellate spariscono dalle ricerche (join con `docs`).
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ..index import pack, unpack
from .detected_face import DetectedFace
from .face_group import FaceGroup
from .person import Person
from .photo_facts import PhotoFacts
from .subject_kind import SubjectKind

if TYPE_CHECKING:
    from ..index import Index

_SCHEMA = """
CREATE TABLE IF NOT EXISTS faces(id INTEGER PRIMARY KEY, doc INTEGER NOT NULL, kind TEXT, box TEXT,
                                 embedding BLOB, cluster INTEGER, person INTEGER);
CREATE INDEX IF NOT EXISTS faces_doc ON faces(doc);
CREATE INDEX IF NOT EXISTS faces_cluster ON faces(cluster);
CREATE TABLE IF NOT EXISTS people(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, kind TEXT,
                                  contact TEXT);
CREATE TABLE IF NOT EXISTS ignored_groups(cluster INTEGER PRIMARY KEY);
"""
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff")


class FaceRepository:
    def __init__(self, index: "Index") -> None:
        self.index = index
        with self.index.conn() as c:
            c.executescript(_SCHEMA)
            columns = {r["name"] for r in c.execute("PRAGMA table_info(people)").fetchall()}
            if "portrait" not in columns:   # il volto scelto come foto di riferimento (indici più vecchi)
                c.execute("ALTER TABLE people ADD COLUMN portrait INTEGER")

    # ------------------------------------------------------------ scrittura
    def save_photo(self, path: str, facts: PhotoFacts, faces: list[DetectedFace] | tuple,
                   faces_checked: bool = False) -> None:
        """Fatti della foto nei metadati (e parole cercabili nei tag) + volti al posto dei precedenti."""
        with self.index.conn() as c:
            row = c.execute("SELECT id, metadata, tags FROM docs WHERE path = ?", (path,)).fetchone()
            if row is None:
                return
            meta, tags = json.loads(row["metadata"] or "{}"), json.loads(row["tags"] or "[]")
            meta["photo"] = {**facts.to_dict(), "faces_checked": faces_checked}
            tags = list(dict.fromkeys([*tags, *facts.search_terms()]))[:30]
            c.execute("UPDATE docs SET metadata = ?, tags = ? WHERE id = ?",
                      (json.dumps(meta, ensure_ascii=False), json.dumps(tags, ensure_ascii=False), row["id"]))
            c.execute("DELETE FROM faces WHERE doc = ?", (row["id"],))
            c.executemany("INSERT INTO faces(doc, kind, box, embedding) VALUES (?, ?, ?, ?)",
                          [(row["id"], f.kind.value, json.dumps(f.box.to_list()),
                            pack(list(f.embedding)) if f.embedding else None) for f in faces])

    def set_clusters(self, assignments: dict[int, int]) -> None:
        with self.index.conn() as c:
            c.executemany("UPDATE faces SET cluster = ? WHERE id = ?", [(g, f) for f, g in assignments.items()])
            # i volti nuovi di un gruppo che ha già un nome prendono quel nome
            c.execute("UPDATE faces SET person = (SELECT person FROM faces f2 WHERE f2.cluster = faces.cluster "
                      "AND f2.person IS NOT NULL LIMIT 1) WHERE person IS NULL AND cluster IS NOT NULL")

    def name_group(self, group: int, name: str, kind: SubjectKind, contact: str | None = None) -> Person:
        person = self.person_named(name, kind, contact)
        with self.index.conn() as c:
            c.execute("UPDATE faces SET person = ? WHERE cluster = ?", (person.id, group))
        return person

    def person_named(self, name: str, kind: SubjectKind = SubjectKind.PERSON, contact: str | None = None) -> Person:
        """La persona con quel nome (creata se non c'è ancora)."""
        with self.index.conn() as c:
            c.execute("INSERT INTO people(name, kind, contact) VALUES (?, ?, ?) ON CONFLICT(name) DO UPDATE SET "
                      "contact = COALESCE(excluded.contact, people.contact)", (name, kind.value, contact))
            row = c.execute("SELECT id, contact FROM people WHERE name = ?", (name,)).fetchone()
        return Person(row["id"], name, kind, row["contact"])

    def assign(self, path: str, to_person: int, person: int | None = None, group: int | None = None) -> int:
        """In questa foto il volto è di un'altra persona: passa a lei (e al suo gruppo, così il prossimo
        raggruppamento non lo riporta indietro). Da una persona con nome o da un volto senza nome."""
        where, value = ("f.person = ?", person) if person is not None else ("f.cluster = ?", group)
        with self.index.conn() as c:
            faces = [r["id"] for r in c.execute(
                f"SELECT f.id FROM faces f JOIN docs d ON d.id = f.doc WHERE {where} AND d.path = ?",
                (value, path)).fetchall()]
            if not faces:
                return 0
            row = c.execute("SELECT cluster FROM faces WHERE person = ? AND cluster IS NOT NULL GROUP BY cluster "
                            "ORDER BY COUNT(*) DESC LIMIT 1", (to_person,)).fetchone()
            target = row["cluster"] if row else c.execute("SELECT COALESCE(MAX(cluster), 0) + 1 g FROM faces").fetchone()["g"]
            marks = ",".join("?" * len(faces))
            c.execute(f"UPDATE faces SET person = ?, cluster = ? WHERE id IN ({marks})", (to_person, target, *faces))
            if person is not None:
                c.execute(f"UPDATE people SET portrait = NULL WHERE id = ? AND portrait IN ({marks})", (person, *faces))
        return len(faces)

    def forget_all(self) -> int:
        """Cancella volti, impronte e nomi (i fatti della scena, non biometrici, restano)."""
        with self.index.conn() as c:
            n = c.execute("SELECT COUNT(*) n FROM faces").fetchone()["n"]
            c.execute("DELETE FROM faces")
            c.execute("DELETE FROM people")
        return int(n)

    # ------------------------------------------------------------ lettura
    def vectors(self, kinds: tuple[SubjectKind, ...]) -> list[tuple[int, Any, int | None]]:
        """(id volto, impronta, gruppo) dei volti con impronta, delle foto ancora presenti."""
        marks = ", ".join("?" for _ in kinds)
        with self.index.conn() as c:
            rows = c.execute(f"SELECT f.id, f.embedding, f.cluster FROM faces f JOIN docs d ON d.id = f.doc "
                             f"WHERE f.embedding IS NOT NULL AND f.kind IN ({marks}) ORDER BY f.id",
                             [k.value for k in kinds]).fetchall()
        return [(r["id"], unpack(r["embedding"]), r["cluster"]) for r in rows]

    def next_group_id(self) -> int:
        with self.index.conn() as c:
            return int(c.execute("SELECT COALESCE(MAX(cluster), 0) + 1 n FROM faces").fetchone()["n"])

    def groups(self, unnamed_only: bool = False, limit: int = 20) -> list[FaceGroup]:
        where = ("WHERE f.cluster IS NOT NULL AND f.cluster NOT IN (SELECT cluster FROM ignored_groups)"
                 + (" AND f.person IS NULL" if unnamed_only else ""))
        with self.index.conn() as c:
            rows = c.execute(f"SELECT f.cluster, f.kind, COUNT(DISTINCT f.doc) photos, p.name FROM faces f "
                             f"JOIN docs d ON d.id = f.doc LEFT JOIN people p ON p.id = f.person {where} "
                             f"GROUP BY f.cluster ORDER BY photos DESC LIMIT ?", (limit,)).fetchall()
        return [FaceGroup(r["cluster"], SubjectKind(r["kind"]), r["photos"], r["name"]) for r in rows]

    # ------------------------------------------------------------ volti ignorati
    def ignore_group(self, group: int) -> None:
        """Non è un volto, o non si riconosce: il gruppo sparisce. Resta però come gruppo, così i volti
        simili che arriveranno ci finiscono dentro invece di riproporsi."""
        with self.index.conn() as c:
            c.execute("INSERT OR IGNORE INTO ignored_groups(cluster) VALUES (?)", (group,))

    def ignored_count(self) -> int:
        with self.index.conn() as c:
            return c.execute("SELECT COUNT(*) n FROM ignored_groups").fetchone()["n"]

    def restore_ignored(self, group: int | None = None) -> int:
        """Rimette nell'elenco un volto nascosto (o tutti)."""
        with self.index.conn() as c:
            if group is not None:
                return c.execute("DELETE FROM ignored_groups WHERE cluster = ?", (group,)).rowcount
            return c.execute("DELETE FROM ignored_groups").rowcount

    def ignored_groups(self) -> list[FaceGroup]:
        """I volti nascosti, con quante foto: per poterli rimettere uno alla volta."""
        with self.index.conn() as c:
            rows = c.execute("SELECT f.cluster, f.kind, COUNT(DISTINCT f.doc) photos FROM faces f "
                             "JOIN ignored_groups i ON i.cluster = f.cluster GROUP BY f.cluster "
                             "ORDER BY photos DESC").fetchall()
        return [FaceGroup(r["cluster"], SubjectKind(r["kind"]), r["photos"]) for r in rows]

    def group(self, group: int) -> FaceGroup | None:
        return next((g for g in self.groups(limit=100_000) if g.id == group), None)

    def people(self) -> list[Person]:
        with self.index.conn() as c:
            rows = c.execute("SELECT p.id, p.name, p.kind, p.contact, COUNT(DISTINCT f.doc) photos FROM people p "
                             "LEFT JOIN faces f ON f.person = p.id GROUP BY p.id ORDER BY photos DESC").fetchall()
        return [Person(r["id"], r["name"], SubjectKind(r["kind"]), r["contact"], r["photos"]) for r in rows]

    def samples(self, group: int, limit: int = 4) -> list[tuple[str, list[float]]]:
        """(foto, rettangolo) dei volti più grandi del gruppo: per mostrarti chi è."""
        with self.index.conn() as c:
            rows = c.execute("SELECT d.path, f.box FROM faces f JOIN docs d ON d.id = f.doc WHERE f.cluster = ? "
                             "ORDER BY json_extract(f.box, '$[2]') DESC LIMIT ?", (group, limit)).fetchall()
        return [(r["path"], json.loads(r["box"])) for r in rows]

    def person_faces(self, person: int, limit: int = 12) -> list[tuple[int, str, list[float]]]:
        """(volto, foto, rettangolo): prima quello scelto come foto di riferimento, poi i più grandi."""
        with self.index.conn() as c:
            rows = c.execute("SELECT f.id, d.path, f.box FROM faces f JOIN docs d ON d.id = f.doc "
                             "LEFT JOIN people p ON p.id = f.person WHERE f.person = ? "
                             "ORDER BY f.id = p.portrait DESC, json_extract(f.box, '$[2]') DESC LIMIT ?",
                             (person, limit)).fetchall()
        return [(r["id"], r["path"], json.loads(r["box"])) for r in rows]

    def person_samples(self, person: int, limit: int = 1) -> list[tuple[str, list[float]]]:
        """(foto, rettangolo) del ritratto di una persona: il volto scelto, altrimenti il più grande."""
        return [(path, box) for _id, path, box in self.person_faces(person, limit)]

    def set_portrait(self, person: int, face: int) -> bool:
        """Sceglie la foto di riferimento tra i volti della persona."""
        with self.index.conn() as c:
            mine = c.execute("SELECT 1 FROM faces WHERE id = ? AND person = ?", (face, person)).fetchone()
            if mine:
                c.execute("UPDATE people SET portrait = ? WHERE id = ?", (face, person))
        return bool(mine)

    def remove_from_person(self, person: int, path: str) -> int:
        """"Non è lui/lei": i volti di quella persona in quella foto perdono il nome e vanno in un gruppo
        tutto loro, così il prossimo raggruppamento non li rimette con lei. Restituisce quanti."""
        return self._detach("f.person = ?", person, path, person)

    def remove_from_group(self, group: int, path: str) -> int:
        """Lo stesso per un gruppo ancora senza nome: quella foto non è di questa faccia."""
        return self._detach("f.cluster = ?", group, path)

    def _detach(self, where: str, value: int, path: str, person: int | None = None) -> int:
        with self.index.conn() as c:
            faces = [r["id"] for r in c.execute(
                f"SELECT f.id FROM faces f JOIN docs d ON d.id = f.doc WHERE {where} AND d.path = ?",
                (value, path)).fetchall()]
            group = c.execute("SELECT COALESCE(MAX(cluster), 0) + 1 g FROM faces").fetchone()["g"]
            for i, face in enumerate(faces):
                c.execute("UPDATE faces SET person = NULL, cluster = ? WHERE id = ?", (group + i, face))
            if faces and person is not None:
                c.execute("UPDATE people SET portrait = NULL WHERE id = ? AND portrait IN (%s)"
                          % ",".join("?" * len(faces)), (person, *faces))
        return len(faces)

    def link_contact(self, person: int, contact: str | None, name: str | None = None) -> None:
        """Collega (o scollega) la persona a un contatto del Mac; il nome del contatto diventa il suo."""
        with self.index.conn() as c:
            c.execute("UPDATE people SET contact = ? WHERE id = ?", (contact, person))
            if name and not c.execute("SELECT 1 FROM people WHERE name = ? AND id != ?", (name, person)).fetchone():
                c.execute("UPDATE people SET name = ? WHERE id = ?", (name, person))

    def boxes(self, person: int | None = None, group: int | None = None) -> dict[str, list[list[float]]]:
        """Dove sta il volto di quella persona (o gruppo) in ogni foto: per cerchiarlo nell'anteprima."""
        where, value = ("f.person = ?", person) if person is not None else ("f.cluster = ?", group)
        out: dict[str, list[list[float]]] = {}
        with self.index.conn() as c:
            for r in c.execute(f"SELECT d.path, f.box FROM faces f JOIN docs d ON d.id = f.doc WHERE {where}",
                               (value,)).fetchall():
                out.setdefault(r["path"], []).append(json.loads(r["box"]))
        return out

    def photos_of(self, person_ids: list[int] | None = None, group: int | None = None) -> list[str]:
        """Foto in cui ci sono TUTTE le persone indicate (o il gruppo)."""
        if group is not None:
            sql, args = "SELECT DISTINCT d.path FROM faces f JOIN docs d ON d.id = f.doc WHERE f.cluster = ?", [group]
        else:
            ids = person_ids or []
            marks = ", ".join("?" for _ in ids)
            sql = (f"SELECT d.path FROM faces f JOIN docs d ON d.id = f.doc WHERE f.person IN ({marks}) "
                   f"GROUP BY d.id HAVING COUNT(DISTINCT f.person) = ?")
            args = [*ids, len(ids)]
        with self.index.conn() as c:
            return [r["path"] for r in c.execute(sql + " ORDER BY d.mtime DESC", args).fetchall()]

    def photos_with(self, min_people: int | None = None, animals: tuple[str, ...] = ()) -> list[str]:
        """Foto per conteggio di persone e/o con animali (dai fatti della scena)."""
        clauses, args = ["json_extract(metadata, '$.photo') IS NOT NULL"], []
        if min_people is not None:
            clauses.append("json_extract(metadata, '$.photo.people') >= ?")
            args.append(min_people)
        if animals:  # animali riconosciuti (cane, gatto) o nella scena (uccello, cavallo…)
            clauses.append("(" + " OR ".join("json_extract(metadata, '$.photo') LIKE ?" for _ in animals) + ")")
            args += [f'%"{a}"%' for a in animals]
        with self.index.conn() as c:
            rows = c.execute(f"SELECT path FROM docs WHERE {' AND '.join(clauses)} ORDER BY mtime DESC", args)
            return [r["path"] for r in rows.fetchall()]

    def photos_to_analyze(self, limit: int, with_faces: bool = False) -> list[str]:
        """Immagini già indicizzate ma non ancora analizzate (scena; e volti, se attivato)."""
        likes = " OR ".join("lower(path) LIKE ?" for _ in IMAGE_EXT)
        todo = "json_extract(metadata, '$.photo') IS NULL" + (
            " OR COALESCE(json_extract(metadata, '$.photo.faces_checked'), 0) = 0" if with_faces else "")
        with self.index.conn() as c:
            rows = c.execute(f"SELECT path FROM docs WHERE ({todo}) AND ({likes}) ORDER BY mtime DESC LIMIT ?",
                             [*(f"%{e}" for e in IMAGE_EXT), limit]).fetchall()
        return [r["path"] for r in rows]
