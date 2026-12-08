"""La tabella dei risultati si costruisce sul contenuto: fatture con emittente e importo, foto con
data e fotocamera; le colonne vuote spariscono; ogni file ha la sua breve spiegazione."""

from folder_intelligence.results.hit import Hit
from folder_intelligence.results.result_table import ResultTable


class FakeIndex:
    def __init__(self, docs):
        self.docs = docs

    def get(self, path):
        return self.docs.get(path)


def test_invoices_get_issuer_amount_and_a_total():
    docs = {f"/d/f{i}.pdf": {"category": "fatture_ricevute",
                             "metadata": {"fields": {"kind": "invoice", "issuer": "Enel"}}} for i in range(3)}
    hits = [Hit(path=p, title="", score=1, description="Bolletta luce di marzo, totale da pagare entro il 2 aprile.",
                amount=a, date="2024-03-12") for p, a in zip(docs, (84.2, 79.1, 1200.0))]
    table = ResultTable.of(hits, FakeIndex(docs))
    assert table["layout"] == "money"
    assert [c["key"] for c in table["columns"]] == ["kind", "issuer", "date", "amount"]
    row = table["rows"][0]
    assert row["path"] == "/d/f0.pdf"
    assert row["cells"]["amount"] == "84,20 €" and row["about"].startswith("Bolletta luce")
    assert table["footer"]["amount"].endswith("1363,30 €")   # come le schede: il punto delle migliaia da 10.000


def test_photos_get_when_and_camera_and_empty_columns_vanish():
    docs = {"/p/a.jpg": {"category": "immagini", "metadata": {"AcquisitionModel": "iPhone 15",
                                                             "ContentCreationDate": "2023-07-01 10:00:00 +0000"}},
            "/p/b.heic": {"category": "immagini", "metadata": {}}}
    hits = [Hit(path=p, title="", score=1, description="Spiaggia al tramonto") for p in docs]
    table = ResultTable.of(hits, FakeIndex(docs))
    assert table["layout"] == "photos"
    assert [c["key"] for c in table["columns"]] == ["taken", "camera"]   # nessuna dimensione nota: niente colonna
    assert table["rows"][0]["cells"]["taken"] == "01/07/2023"


def test_a_long_description_becomes_one_short_line():
    text = "Contratto di locazione dell'appartamento di via Roma. " + "Clausole e condizioni varie. " * 10
    about = ResultTable.about(Hit(path="/x.pdf", title="", score=1, description=text))
    assert about.startswith("Contratto di locazione") and len(about) <= 160


def test_asking_for_invoices_gives_the_amount_table_even_with_other_files():
    docs = {"/d/a.txt": {"category": "documenti"}, "/d/b.txt": {"category": "documenti"},
            "/d/f.pdf": {"category": "documenti", "metadata": {"fields": {"kind": "invoice"}}}}
    hits = [Hit(path=p, title="", score=1, amount=12.0 if p.endswith("f.pdf") else None) for p in docs]
    assert ResultTable.of(hits, FakeIndex(docs), "le fatture di marzo")["layout"] == "money"
    assert ResultTable.of(hits, FakeIndex(docs), "appunti")["layout"] == "documents"


def test_a_cud_read_as_an_identity_document_is_a_tax_document():
    docs = {"/d/CUD_2022.pdf": {"name": "CUD_2022.pdf", "description": "Certificazione di lavoro per Stefano",
                                "metadata": {"fields": {"kind": "id_document", "issuer": "NEXTIP SRL"}}}}
    hits = [Hit(path=p, title="", score=1) for p in docs]
    table = ResultTable.of(hits, FakeIndex(docs))
    assert table["rows"][0]["cells"]["kind"] in ("Documento fiscale", "Tax document")
