"""Contatti da sistemare: ogni regola (strategia) guarda un contatto e propone una correzione."""

from .card_fix import CardFix
from .fix_finder import FIX_RULES, find_fixes, fix_card

__all__ = ["CardFix", "FIX_RULES", "find_fixes", "fix_card"]
