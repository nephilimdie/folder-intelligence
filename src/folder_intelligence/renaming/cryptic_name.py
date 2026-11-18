"""Nomi che non dicono niente del contenuto: IMG_1234, DOC_19884, scan0001, document (3), codici…"""

from __future__ import annotations

import re
from .. import vocab

# prefissi tecnici di fotocamere e scanner (uguali in ogni lingua) + parole generiche del vocabolario
_CAMERA = re.compile(rf"^(img|dsc|dscn|dscf|pxl|mvimg|vid|doc|whatsapp image|{vocab.alt('files.generic_names')})"
                     r"[\s_\-]*[\d\s_\-().:]*$", re.I)
_APP = re.compile(rf"^(chatgpt image|dall[·.\- ]?e|whatsapp (image|video|audio)|telegram|signal-|photo ?\d|image ?\d|"
                  rf"{vocab.alt('files.screenshot_names')})", re.I)   # nomi dati dalle app
_HEX = re.compile(r"^[0-9a-f\-]{12,}$", re.I)
_CODE = re.compile(r"^(?=.*\d)[A-Z0-9_\-]{8,}$")          # BSSSFN85E20Z107W, DOC_1988430403


def is_cryptic(stem: str) -> bool:
    name = re.sub(r"\s*\(\d+\)$", "", stem.strip())
    if not name or _CAMERA.match(name) or _APP.match(name) or _HEX.match(name) or _CODE.match(name):
        return True
    letters = sum(c.isalpha() for c in name)
    digits = sum(c.isdigit() for c in name)
    return digits > letters      # "01-2024_3", "20240511_123045"
