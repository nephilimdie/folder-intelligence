"""Albero dei prefissi (Trie): tutte le voci che iniziano con un prefisso, in tempo proporzionale al prefisso."""

from __future__ import annotations

from typing import Any


class PrefixTrie:
    def __init__(self) -> None:
        self._root: dict[str, Any] = {}

    def insert(self, word: str, item: Any) -> None:
        node = self._root
        for char in word:
            node = node.setdefault(char, {})
        node.setdefault("\0", []).append(item)   # "\0": voci che finiscono qui

    def starting_with(self, prefix: str) -> list[Any]:
        node = self._root
        for char in prefix:
            if char not in node:
                return []
            node = node[char]
        out, stack = [], [node]
        while stack:
            current = stack.pop()
            for key, child in current.items():
                if key == "\0":
                    out += child
                else:
                    stack.append(child)
        return out
