"""Etichette della classificazione di Apple (in inglese) → parole italiane per la ricerca."""

from __future__ import annotations

LABELS_IT = {
    "people": "persone", "adult": "adulto", "child": "bambino", "baby": "neonato", "crowd": "folla",
    "portrait": "ritratto", "selfie": "selfie", "wedding": "matrimonio", "party": "festa", "birthday": "compleanno",
    "animal": "animale", "dog": "cane", "cat": "gatto", "bird": "uccello", "horse": "cavallo", "fish": "pesce",
    "beach": "spiaggia", "sea": "mare", "ocean": "mare", "lake": "lago", "river": "fiume", "mountain": "montagna",
    "snow": "neve", "forest": "bosco", "tree": "albero", "flower": "fiore", "garden": "giardino", "park": "parco",
    "sky": "cielo", "sunset": "tramonto", "sunrise": "alba", "night": "notte", "city": "città",
    "building": "edificio", "church": "chiesa", "bridge": "ponte", "street": "strada", "car": "auto",
    "bicycle": "bicicletta", "train": "treno", "airplane": "aereo", "boat": "barca",
    "food": "cibo", "meal": "pasto", "pizza": "pizza", "cake": "torta", "wine": "vino", "coffee": "caffè",
    "restaurant": "ristorante", "kitchen": "cucina", "room": "stanza", "office": "ufficio",
    "document": "documento", "receipt": "scontrino", "screenshot": "schermata", "text": "testo",
    "sport": "sport", "ball": "palla", "pool": "piscina", "concert": "concerto", "museum": "museo",
}


def to_italian(label: str) -> str:
    return LABELS_IT.get(label.lower(), label.lower().replace("_", " "))
