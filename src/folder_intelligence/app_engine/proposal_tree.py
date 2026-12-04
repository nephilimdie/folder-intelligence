"""La proposta di riordino come due alberi da sfogliare: com'è adesso (cartelle, sottocartelle e file)
e come sarà (le cartelle di destinazione, anche annidate, con i file che arrivano e da dove)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import organizer

MAX_FILES = 300   # per cartella, nell'albero di adesso: oltre si dice solo quanti altri (dopo: tutti, si spuntano)


class ProposalTree:
    @staticmethod
    def before(root: Path, paths: list[Path]) -> dict[str, Any]:
        tree = ProposalTree._node("", "")
        for path in sorted(paths, key=lambda p: p.as_posix().lower()):
            parts = path.relative_to(root).parts
            node = tree
            node["count"] += 1
            for i, part in enumerate(parts[:-1]):
                node = ProposalTree._child(node, part, "/".join(parts[:i + 1]))
                node["count"] += 1
            ProposalTree._add_file(node, parts[-1])
        return ProposalTree._finish(tree)

    @staticmethod
    def after(root: Path, plan: organizer.Plan) -> dict[str, Any]:
        tree = ProposalTree._node("", "")
        for move in plan.moves:
            src, dst = Path(move.src), Path(move.dst)
            parts = dst.relative_to(root).parts
            node = tree
            node["count"] += 1
            for i, part in enumerate(parts[:-1]):
                rel = "/".join(parts[:i + 1])
                node = ProposalTree._child(node, part, rel, new=not (root / rel).is_dir())
                node["count"] += 1
            origin = src.parent.relative_to(root).as_posix() if src.parent != root else ""
            node["files"].append({"src": move.src, "name": dst.name, "from": origin})
        return ProposalTree._finish(tree)

    @staticmethod
    def _node(name: str, path: str, new: bool = False) -> dict[str, Any]:
        return {"name": name, "path": path, "count": 0, "new": new, "folders": {}, "files": [], "more": 0}

    @staticmethod
    def _child(node: dict[str, Any], name: str, path: str, new: bool = False) -> dict[str, Any]:
        return node["folders"].setdefault(name, ProposalTree._node(name, path, new))

    @staticmethod
    def _add_file(node: dict[str, Any], item: Any) -> None:
        if len(node["files"]) < MAX_FILES:
            node["files"].append(item)
        else:
            node["more"] += 1

    @staticmethod
    def _finish(node: dict[str, Any]) -> dict[str, Any]:
        node["folders"] = [ProposalTree._finish(child) for _name, child in
                           sorted(node["folders"].items(), key=lambda kv: kv[0].lower())]
        return node
