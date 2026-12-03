"""Cosa chiede davvero una ricerca, oltre alle parole: "il MIO cv AGGIORNATO" (DTO).

- `mine`: c'è un possessivo (mio, mia, my…): contano i documenti con il nome di chi usa l'app;
- `recent`: aggiornato, ultimo, più recente, latest…: i più recenti prima (non sono parole da cercare);
- `kinds`: tipo di file nominato (vocale, audio, video, foto, email, pdf): quei file vengono prima;
- `text`: le parole da cercare, con i sinonimi fissi (cv → curriculum), senza "dove si parla di".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .. import vocab


@dataclass(frozen=True)
class QueryIntent:
    text: str
    recent: bool = False
    mine: bool = False
    kinds: tuple[str, ...] = ()

    @classmethod
    def parse(cls, query: str) -> "QueryIntent":
        text = query
        # "mia moglie", "mio figlio": non sono documenti tuoi
        mine = _cut(rf"\b(?:{vocab.alt('search.mine')})\b(?!\s+(?:{vocab.alt('search.relatives')})\b)", text)
        text = mine[1]
        recent = _cut(rf"\b(?:{vocab.alt('search.recent')})\b", text)
        text = recent[1]
        kinds, text = _kinds(text)
        text = re.sub(rf"\b(?:{vocab.alt('search.about')})", " ", text, flags=re.I)
        for word, same in sorted(vocab.table("search.synonyms").items(), key=lambda kv: -len(kv[0])):
            text = re.sub(rf"\b{re.escape(word)}\b", same, text, flags=re.I)
        text = re.sub(r"\s{2,}", " ", text).strip(" ,.?!")
        return cls(text or ("" if kinds else query.strip()), recent=recent[0], mine=mine[0], kinds=kinds)

    def with_sentence(self, sentence: str) -> "QueryIntent":
        """Possessivi e "aggiornato" letti anche dalla frase originale (l'AI a volte li toglie dalla ricerca)."""
        said = QueryIntent.parse(sentence) if sentence else self
        return QueryIntent(self.text, recent=self.recent or said.recent, mine=self.mine or said.mine,
                           kinds=self.kinds or said.kinds)

    @property
    def type_only(self) -> bool:
        """Chiede solo un tipo di file ("i modelli AI", "i vocali"): si elencano, non si cerca del testo."""
        from ..index import query_terms

        return bool(self.kinds) and not query_terms(self.text)

    @property
    def words(self) -> list[str]:
        return [w for w in re.findall(r"\w+", self.text.lower()) if len(w) > 2]


PRECISE_KINDS = ("ai_models", "audio", "video", "images", "email", "pdf")   # "documenti" è troppo generico


def _kinds(text: str) -> tuple[tuple[str, ...], str]:
    """Tipi di file nominati nella richiesta e richiesta senza quelle parole ("il vocale" → audio)."""
    from ..results.constants import TYPE_WORDS

    found = []
    for kind in PRECISE_KINDS:
        for word in sorted(TYPE_WORDS.get(kind, []), key=len, reverse=True):
            pattern = rf"\b\w*{re.escape(word)}\w*\b"
            if re.search(pattern, text, flags=re.I):
                found.append(kind)
                text = re.sub(pattern, " ", text, flags=re.I)
    if "ai_models" in found:   # "modelli AI per le immagini": immagini descrive il modello, non è un tipo di file
        return ("ai_models",), text
    return tuple(dict.fromkeys(found)), text


def _cut(pattern: str, text: str) -> tuple[bool, str]:
    """(trovato?, testo senza quelle parole)."""
    out, n = re.subn(pattern, " ", text, flags=re.I)
    return n > 0, out
