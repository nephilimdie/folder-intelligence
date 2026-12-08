"""Domande di seguito sugli importi: "qual è la più cara?" riordina la ricerca in corso, non ne fa una nuova."""

from folder_intelligence.results.hit import Hit
from folder_intelligence.results.result_set import ResultSet
from folder_intelligence.search_followup import modifiers


def test_most_expensive_and_cheapest_reorder_the_current_search():
    hits = [Hit(path=f"/d/{n}.pdf", title=n, score=1, amount=a) for n, a in (("a", 3.4), ("b", 200.33), ("c", None), ("d", 51.0))]
    rs = ResultSet(query="fattura", root="", hits=hits)
    assert "expensive" in modifiers("qual è la più cara?")
    rs.refine("qual è la più cara?")
    assert [h.title for h in rs.visible()] == ["b", "d", "a", "c"]   # senza importo in fondo
    rs.refine("e la più economica?")
    assert rs.visible()[0].title == "a"


def test_a_bank_balance_is_not_the_most_expensive_invoice():
    hits = [Hit(path="/d/conto.pdf", title="Estratto conto", score=1, amount=6206.22, kind="bank_statement"),
            Hit(path="/d/cdi.pdf", title="Fattura CDI", score=1, amount=51.0, kind="invoice"),
            Hit(path="/d/x.pdf", title="Ricevuta", score=1, amount=17.2)]
    rs = ResultSet(query="fatture", root="", hits=hits)
    rs.refine("qual è la più cara?")
    assert [h.title for h in rs.visible()] == ["Fattura CDI", "Ricevuta", "Estratto conto"]
    only_balances = ResultSet(query="estratti conto", root="", hits=[hits[0]])
    only_balances.refine("il più alto")   # only balances: they are compared among themselves
    assert only_balances.visible()[0].title == "Estratto conto"


def test_the_app_hears_the_answer_to_a_follow_up_not_the_count():
    from folder_intelligence.commands.results_reply import follow_up_reply

    hits = [Hit(path=f"/d/{n}.pdf", title=n, score=1, amount=a) for n, a in (("Fattura CDI", 51.0), ("b", 17.2), ("c", 3.4))]
    reply = follow_up_reply(ResultSet(query="le fatture del 2019", root="", hits=hits), "qual è la più cara?")
    assert reply.data["reply"] == "La più cara è «Fattura CDI»: 51,00 €. Gli altri 2 file seguono per importo."
    one = follow_up_reply(ResultSet(query="q", root="", hits=hits[:2]), "e la più economica?")
    assert one.data["reply"] == "La più economica è «b»: 17,20 €. L'altro file segue per importo."


def test_amounts_are_written_the_same_way_everywhere():
    from folder_intelligence.results.money import money

    assert [money(v) for v in (84.2, 6206.22, 12400)] == ["84,20 €", "6206,22 €", "12.400,00 €"]
