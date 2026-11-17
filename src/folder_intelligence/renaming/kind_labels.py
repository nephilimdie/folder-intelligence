"""Come si chiama ogni tipo di documento nel nome di un file."""

from __future__ import annotations

from ..documents import DocumentKind
from ..i18n import N_, _

LABELS = {
    DocumentKind.RECEIPT: N_("Scontrino"), DocumentKind.INVOICE: N_("Fattura"), DocumentKind.BILL: N_("Bolletta"),
    DocumentKind.BANK_STATEMENT: N_("Estratto conto"), DocumentKind.PAYSLIP: N_("Busta paga"),
    DocumentKind.CONTRACT: N_("Contratto"), DocumentKind.TICKET: N_("Biglietto"),
    DocumentKind.ID_DOCUMENT: N_("Documento d'identità"), DocumentKind.LETTER: N_("Lettera"),
}


def label(kind: DocumentKind) -> str:
    return _(LABELS[kind]) if kind in LABELS else ""
