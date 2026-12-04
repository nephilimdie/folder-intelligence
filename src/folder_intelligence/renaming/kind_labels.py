"""Come si chiama ogni tipo di documento nel nome di un file."""

from __future__ import annotations

from ..documents import DocumentKind
from ..i18n import N_, _

LABELS = {
    DocumentKind.RECEIPT: N_("kind_labels.receipt"), DocumentKind.INVOICE: N_("kind_labels.invoice"), DocumentKind.BILL: N_("kind_labels.bill"),
    DocumentKind.BANK_STATEMENT: N_("kind_labels.bank_statement"), DocumentKind.PAYSLIP: N_("kind_labels.payslip"),
    DocumentKind.CONTRACT: N_("kind_labels.contract"), DocumentKind.TICKET: N_("kind_labels.ticket"),
    DocumentKind.ID_DOCUMENT: N_("kind_labels.id_document"), DocumentKind.LETTER: N_("kind_labels.letter"),
    DocumentKind.TAX_DOCUMENT: N_("kind_labels.tax_document"), DocumentKind.CERTIFICATE: N_("kind_labels.certificate"),
}


def label(kind: DocumentKind) -> str:
    return _(LABELS[kind]) if kind in LABELS else ""
