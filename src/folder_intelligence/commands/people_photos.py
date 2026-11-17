"""Foto per persone e animali: "foto di Marco", "foto con Marco e Giulia", "foto con almeno 2 persone",
"foto di animali", "foto di gatti"."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from ..people import name_cache
from .base import Command, Request
from .results_reply import results_reply

NUMBERS = {"una": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "dieci": 10,
           "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
ANIMALS = {"gatt": ("cat",), "cat": ("cat",), "can": ("dog",), "dog": ("dog",), "uccell": ("bird",),
           "bird": ("bird",), "cavall": ("horse",), "horse": ("horse",),
           "animal": ("cat", "dog", "bird", "horse", "animal")}


def _number(word: str) -> int | None:
    return int(word) if word.isdigit() else NUMBERS.get(word)


class PeoplePhotosCommand(Command):
    name = "people_photos"
    group = "ricerca"
    needs_folder = False
    description = N_("Trova foto per persone riconosciute, numero di persone o animali")
    examples = (N_("foto con almeno 2 persone"), N_("foto di animali"))
    priority = 30
    params = ("names", "min_people", "animals")

    def match(self, req: Request):
        if not re.search(r"\b(?:foto|fotografie|immagini|photos?|pictures?)\b", req.norm):
            return None
        m = re.search(r"\b(?:almeno|piu di|con|with|at least|more than)\s+(\w+)\s+(?:persone|people|persons)", req.norm)
        if m and _number(m.group(1)):
            extra = 1 if m.group(0).startswith(("piu di", "more than")) else 0
            return {"min_people": _number(m.group(1)) + extra}
        m = re.search(r"\b(?:di|del|della|dello|dei|delle|degli|con|col|of|with)\s+(?:i\s+|il\s+|la\s+|the\s+|mio\s+|mia\s+|miei\s+|mie\s+|my\s+)?"
                      r"(animal\w*|gatt\w*|can[ei]\b|cats?|dogs?|uccell\w*|birds?|cavall\w*|horses?)", req.norm)
        if m:
            word = m.group(1)
            return {"animals": next(v for k, v in ANIMALS.items() if word.startswith(k))}
        m = re.search(r"\b(?:di|con|insieme a|of|with)\s+(.+?)\s*[?.!]?$", req.text, re.I)
        names = [n.strip() for n in re.split(r",|\s+e\s+|\s+and\s+", m.group(1))] if m else []
        names = [re.sub(r"^(?:il|la|lo|the)\s+", "", n, flags=re.I) for n in names if n]
        return {"names": names} if names and all(name_cache.is_known(n) for n in names) else None

    async def run(self, ctx, intent: Intent) -> str:
        repo, args = ctx.people.repository, intent.args
        if args.get("names"):
            found, missing = ctx.people.find_people(list(args["names"]))
            if missing:
                return _("Non conosco: {names}. Scrivi 'persone nelle foto' per dare un nome ai gruppi.",
                         names=", ".join(missing))
            paths, title = repo.photos_of([p.id for p in found]), " + ".join(p.name for p in found)
        elif args.get("min_people"):
            n = int(args["min_people"])
            paths, title = repo.photos_with(min_people=n), _("almeno {n} persone", n=n)
        elif args.get("animals"):
            animals = tuple(args["animals"])
            paths, title = repo.photos_with(animals=animals), _("animali") if len(animals) > 1 else animals[0]
        else:
            return _("Che foto cerchi? Es. 'foto di Marco', 'foto con almeno 2 persone', 'foto di animali'.")
        if not paths:
            pending = ctx.people.pending()
            return _("Nessuna foto per «{title}».", title=title) + (
                " " + _("Ci sono ancora {n} foto da analizzare: riprova più tardi.", n=pending) if pending else "")
        rs = results.ResultSet.from_paths(title, paths, ctx.intelligence.index, "foto")
        ctx.last_results = rs
        head = _("📷 {n} foto per «{title}».", n=len(paths), title=title)
        if len(paths) > len(rs.hits):
            head += " " + _("Nel box le {shown} più recenti: aggiungi un filtro (es. 'del 2024').", shown=len(rs.hits))
        return results_reply(rs, head)
