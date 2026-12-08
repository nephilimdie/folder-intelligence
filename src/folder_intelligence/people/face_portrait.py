"""Il ritratto di un volto ritagliato dalla sua foto: JPEG in memoria, mai salvato su disco.
Piccolo e stretto per le miniature di Persone, più grande e con margine come foto di un contatto."""

from __future__ import annotations

from pathlib import Path


def face_jpeg(sample: tuple[str, list[float]], side: int, margin: float = 0.0) -> bytes | None:
    import cv2

    from ..people.face_box import FaceBox
    from ..photo_search.signature_reader import SignatureReader

    path, box = sample
    img = SignatureReader().load(Path(path), 1600)
    if img is None:
        return None
    x0, y0, x1, y1 = FaceBox.from_list(box).pixels(img.shape[1], img.shape[0])
    if margin:   # un po' di spazio attorno al viso, quadrato, dentro la foto
        cx, cy, half = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) * (0.5 + margin)
        x0, x1 = max(0, round(cx - half)), min(img.shape[1], round(cx + half))
        y0, y1 = max(0, round(cy - half)), min(img.shape[0], round(cy + half))
    face = img[y0:y1, x0:x1]
    if face.size == 0:
        return None
    longest = max(face.shape[:2])
    if longest > side:
        scale = side / longest
        face = cv2.resize(face, (round(face.shape[1] * scale), round(face.shape[0] * scale)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", face, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return buf.tobytes() if ok else None
