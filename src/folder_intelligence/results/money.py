"""Un importo scritto come lo scrive il Mac in italiano: "84,20 €", "6206,22 €", "12.400,00 €".

Unica regola per tabella, risposte e filtri, uguale alle schede dell'app (che usano il formato del
sistema): il punto delle migliaia compare solo da 10.000 in su, come vuole lo standard italiano."""

from __future__ import annotations


def money(value: float) -> str:
    whole = f"{value:,.2f}"
    if abs(value) < 10_000:
        whole = whole.replace(",", "")
    return whole.replace(",", " ").replace(".", ",").replace(" ", ".") + " €"
