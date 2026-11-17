"""Di chi è un volto riconosciuto: una persona o un animale domestico."""

from __future__ import annotations

from enum import Enum


class SubjectKind(str, Enum):
    PERSON = "person"
    CAT = "cat"
    DOG = "dog"

    @classmethod
    def parse(cls, value: object) -> "SubjectKind":
        text = str(value or "").lower()
        return cls.CAT if "cat" in text or "gatt" in text else cls.DOG if "dog" in text or "can" in text \
            else cls.PERSON

    @property
    def is_pet(self) -> bool:
        return self is not SubjectKind.PERSON
