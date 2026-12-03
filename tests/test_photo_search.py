"""Ricerca per foto: copie, ritagli, rotazioni trovate; foto diverse escluse; firme salvate nell'indice."""

import asyncio

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

from folder_intelligence.index import Index  # noqa: E402
from folder_intelligence.intelligence import DocumentIntelligence  # noqa: E402
from folder_intelligence.photo_search import MatchKind, PhotoFinder  # noqa: E402


def scene(seed: int, w: int = 900, h: int = 600):
    """Un'immagine con forme e colori riconoscibili (diversa per ogni seed)."""
    rng = np.random.default_rng(seed)
    img = np.full((h, w, 3), rng.integers(0, 255, 3), np.uint8)
    for _ in range(40):
        color = tuple(int(c) for c in rng.integers(0, 255, 3))
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        cv2.circle(img, (x, y), int(rng.integers(10, 90)), color, -1)
        cv2.rectangle(img, (x, y), (x + int(rng.integers(10, 120)), y + int(rng.integers(10, 80))), color[::-1], 3)
    return cv2.GaussianBlur(img, (3, 3), 0)


def test_finds_copies_crops_and_rotations_but_not_other_photos(tmp_path):
    src = scene(1)
    h, w = src.shape[:2]
    cv2.imwrite(str(tmp_path / "originale.jpg"), src)
    cv2.imwrite(str(tmp_path / "piccola.jpg"), cv2.resize(src, (w // 3, h // 3)), [cv2.IMWRITE_JPEG_QUALITY, 55])
    cv2.imwrite(str(tmp_path / "copia.png"), src)
    cv2.imwrite(str(tmp_path / "ritaglio.jpg"), src[h // 5: h * 4 // 5, w // 6: w * 5 // 6])
    rot = cv2.getRotationMatrix2D((w / 2, h / 2), 8, 0.9)
    cv2.imwrite(str(tmp_path / "ruotata.jpg"), cv2.warpAffine(src, rot, (w, h)))
    for seed in (2, 3, 4):
        cv2.imwrite(str(tmp_path / f"altra{seed}.jpg"), scene(seed))
    di = DocumentIntelligence(None, index=Index(), use_vision=False)
    asyncio.run(di.analyze_many(sorted(tmp_path.glob("*.*g")), deep=False))
    finder = PhotoFinder(di.index)
    found = {m.path.rsplit("/", 1)[-1]: m.kind for m in finder.find(tmp_path / "originale.jpg")
             if m.kind is not MatchKind.CONTENT}
    assert found.get("piccola.jpg") is MatchKind.SAME and found.get("copia.png") is MatchKind.SAME
    assert "ritaglio.jpg" in found and "ruotata.jpg" in found
    assert not any(n.startswith("altra") for n in found)
    with di.index.conn() as c:   # firme salvate: la seconda ricerca non rilegge le immagini
        assert c.execute("SELECT COUNT(*) FROM photo_signatures").fetchone()[0] == 7


def test_dragging_an_image_into_the_chat_asks_to_find_it(tmp_path):
    from folder_intelligence import intents

    photo = tmp_path / "Foto Mare.jpg"
    cv2.imwrite(str(photo), scene(5))
    escaped = str(photo).replace(" ", "\\ ")
    intent = intents.parse(f"dove si trova questa foto? {escaped}")
    assert intent.type == "find_photo" and intent.path == photo
    assert intents.parse(f"find photos similar to {escaped}").type == "find_photo"


def test_a_dragged_image_never_goes_to_the_folder_wide_similar_command(tmp_path):
    from folder_intelligence import intents
    from folder_intelligence.router import SHORTCUTS

    photo = tmp_path / "mare.jpg"
    cv2.imwrite(str(photo), scene(6))
    assert intents.parse(f"trovami le foto simili a {photo}").type == "find_photo"
    assert "find_photo" in SHORTCUTS   # l'AI non può trasformarla in "foto simili" di tutta la cartella
