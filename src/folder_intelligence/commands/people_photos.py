"""Foto per persone e animali: "foto di Marco", "foto con Marco e Giulia", "foto con almeno 2 persone",
"foto di animali", "foto di gatti"."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from ..people import name_cache
from .. import vocab
from .base import Command, Request
from .results_reply import results_reply

NUMBERS = vocab.table("common.numbers")
ANIMALS = vocab.table("people.animals")   # regex della parola → animali (cat, dog, …)


def _number(word: str) -> int | None:
    return int(word) if word.isdigit() else NUMBERS.get(word)


class PeoplePhotosCommand(Command):
    name = "people_photos"
    group = "ricerca"
    needs_folder = False
    description = N_("people_photos.finds_photos_recognised_people_number_people")
    examples = (N_("people_photos.photos_least_2_people"), N_("people_photos.photos_animals"))
    priority = 30
    params = ("names", "min_people", "animals")

    def match(self, req: Request):
        if not re.search(rf"\b(?:{vocab.alt('people.photos')})\b", req.norm):
            return None
        m = re.search(rf"\b(?:{vocab.alt('people.at_least')})\s+(\w+)\s+(?:{vocab.alt('people.persons')})", req.norm)
        if m and _number(m.group(1)):
            extra = 1 if re.match(rf"(?:{vocab.alt('people.more_than')})\b", m.group(0)) else 0
            return {"min_people": _number(m.group(1)) + extra}
        m = re.search(rf"\b(?:{vocab.alt('people.of')})\s+(?:(?:{vocab.alt('people.possessive')})\s+)?"
                      rf"({'|'.join(ANIMALS)})", req.norm)
        if m:
            word = m.group(1)
            return {"animals": tuple(next(v for k, v in ANIMALS.items() if re.fullmatch(k, word)))}
        m = re.search(rf"\b(?:{vocab.alt('people.with')})\s+(.+?)\s*[?.!]?$", req.text, re.I)
        names = [n.strip() for n in re.split(rf",|\s+(?:{vocab.alt('people.and')})\s+", m.group(1))] if m else []
        names = [re.sub(rf"^(?:{vocab.alt('search.articles')})\s+", "", n, flags=re.I) for n in names if n]
        return {"names": names} if names and all(name_cache.is_known(n) for n in names) else None

    async def run(self, ctx, intent: Intent) -> str:
        repo, args = ctx.people.repository, intent.args
        if args.get("names"):
            found, missing = ctx.people.find_people(list(args["names"]))
            if missing:
                return _("people_photos.dont_know_type_people_my",
                         names=", ".join(missing))
            paths, title = repo.photos_of([p.id for p in found]), " + ".join(p.name for p in found)
        elif args.get("min_people"):
            n = int(args["min_people"])
            paths, title = repo.photos_with(min_people=n), _("people_photos.least_people", n=n)
        elif args.get("animals"):
            animals = tuple(args["animals"])
            paths, title = repo.photos_with(animals=animals), _("people_photos.animals") if len(animals) > 1 else animals[0]
        else:
            return _("people_photos.which_photos_photos_marco_photos_least")
        if not paths:
            pending = ctx.people.pending()
            return _("people_photos.no_photos", title=title) + (
                " " + _("people_photos.there_are_still_photos_analyse_try", n=pending) if pending else "")
        rs = results.ResultSet.from_paths(title, paths, ctx.intelligence.index, N_("sources.photos"))
        ctx.last_results = rs
        head = _("people_photos.photos", n=len(paths), title=title)
        if len(paths) > len(rs.hits):
            head += " " + _("people_photos.box_shows_most_recent_add_filter", shown=len(rs.hits))
        return results_reply(rs, head)
