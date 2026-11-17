"""Nomi che non dicono niente del contenuto: IMG_1234, DOC_19884, scan0001, document (3), codici…"""

from __future__ import annotations

import re

_CAMERA = re.compile(r"^(img|dsc|dscn|dscf|pxl|mvimg|vid|photo|foto|pic|image|screenshot|schermata|scan|"
                     r"scansione|doc|document|documento|file|download|untitled|senza titolo|nuovo documento|"
                     r"new document|whatsapp image|cattura)[\s_\-]*[\d\s_\-().:]*$", re.I)
_APP = re.compile(r"^(chatgpt image|dall[·.\- ]?e|whatsapp (image|video|audio)|telegram|signal-|screen ?shot|"
                  r"schermata|istantanea|cattura di schermata|photo ?\d|image ?\d)", re.I)   # nomi dati dalle app
_HEX = re.compile(r"^[0-9a-f\-]{12,}$", re.I)
_CODE = re.compile(r"^(?=.*\d)[A-Z0-9_\-]{8,}$")          # BSSSFN85E20Z107W, DOC_1988430403


def is_cryptic(stem: str) -> bool:
    name = re.sub(r"\s*\(\d+\)$", "", stem.strip())
    if not name or _CAMERA.match(name) or _APP.match(name) or _HEX.match(name) or _CODE.match(name):
        return True
    letters = sum(c.isalpha() for c in name)
    digits = sum(c.isdigit() for c in name)
    return digits > letters      # "01-2024_3", "20240511_123045"
