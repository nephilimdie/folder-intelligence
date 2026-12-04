"""Costanti dei risultati di ricerca: limiti, gruppi di tipi, parole per riconoscerli."""

from __future__ import annotations

from ..i18n import N_
from .. import vocab

MAX_HITS = 100
HISTORY = 15

TYPE_GROUPS = {
    "pdf": {".pdf"},
    "images": {".jpg", ".jpeg", ".png", ".heic", ".heif", ".gif", ".webp", ".tif", ".tiff", ".bmp"},
    "documents": {".pdf", ".doc", ".docx", ".odt", ".pages", ".rtf", ".txt", ".md"},
    "sheets": {".xls", ".xlsx", ".numbers", ".ods", ".csv"},
    "slides": {".ppt", ".pptx", ".key", ".odp"},
    "video": {".mp4", ".mov", ".m4v", ".mkv", ".avi"},
    "audio": {".mp3", ".m4a", ".wav", ".aac", ".flac", ".opus"},
    "email": {".eml", ".emlx", ".msg"},
}
TYPE_WORDS = vocab.groups("refine.types")   # tipo di file → parole che lo nominano, in ogni lingua
SORT_LABELS = {"relevance": N_("constants.relevance"), "date": N_("common.date"), "name": N_("common.name"), "size": N_("constants.size"),
               "amount": N_("constants.amount_high"), "amount_asc": N_("constants.amount_low")}
