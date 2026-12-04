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
