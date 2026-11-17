"""Rinomina intelligente: nomi nuovi in base al contenuto capito (data, tipo, emittente, titolo)."""

from .cryptic_name import is_cryptic
from .name_builder import NameBuilder
from .name_proposal import NameProposal
from .rename_planner import RenamePlanner
from .skip_reason import SkipReason

__all__ = ["NameBuilder", "NameProposal", "RenamePlanner", "SkipReason", "is_cryptic"]
