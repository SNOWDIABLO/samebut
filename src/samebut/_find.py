"""Why is this value not in the collection?"""

from __future__ import annotations

import difflib
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from typing import Any

from ._explain import check_rules, compare
from ._report import Explanation, Status, short


@dataclass(frozen=True)
class Search:
    """The answer of :func:`samebut.find`."""

    value: Any
    present: bool
    same_but: tuple[Explanation, ...] = ()
    """The values that are the same "but", fewest reasons first."""
    close: tuple[Any, ...] = ()
    """When there is none: the texts that resemble it most."""

    def __str__(self) -> str:
        name = short(self.value)
        if self.present:
            return f"{name} is there."
        if self.same_but:
            return f"{name} is not there, but:\n" + "\n".join(map(str, self.same_but[:3]))
        if self.close:
            return f"{name} is not there. Closest: {', '.join(map(short, self.close))}."
        return f"{name} is not there, and nothing looks like it."


def find(value: Any, collection: Iterable[Any], *, skip: Collection[str] = ()) -> Search:
    """Look for ``value`` in a list, a set or the keys of a dictionary.

    When it is not there, say what comes closest and why it is not equal.
    """
    check_rules(skip)
    found = []
    texts = []
    for other in collection:
        status, reasons = compare(value, other, frozenset(skip))
        if status is Status.EQUAL:
            return Search(value, True)
        if status is Status.SAME_BUT:
            found.append(Explanation(value, other, status, reasons))
        elif isinstance(other, str):
            texts.append(other)
    found.sort(key=lambda explanation: len(explanation.reasons))
    close: list[str] = []
    if not found and isinstance(value, str):
        close = difflib.get_close_matches(value, texts, n=3, cutoff=0.7)
    return Search(value, False, tuple(found), tuple(close))
