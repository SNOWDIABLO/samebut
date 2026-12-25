"""Bring together two lists whose values should be the same."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Collection, Hashable, Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from . import _readings
from ._explain import check_rules, compare, is_missing, is_number
from ._report import Reason, Status, short
from ._text import RULE_SETS, fold, text_keys


@dataclass(frozen=True)
class Pair:
    """Two items that go together, and what keeps their values from being equal."""

    left: Any
    right: Any
    left_value: Any
    right_value: Any
    reasons: tuple[Reason, ...] = ()

    def __str__(self) -> str:
        reasons = "; ".join(map(str, self.reasons))
        return f"{short(self.left_value)} ~ {short(self.right_value)}" + (
            f": {reasons}" if reasons else ""
        )


@dataclass(frozen=True)
class Matching:
    """The answer of :func:`samebut.match`."""

    equal: list[Pair] = field(default_factory=list)
    same_but: list[Pair] = field(default_factory=list)
    """Same value once the reasons are set aside."""
    maybe: list[Pair] = field(default_factory=list)
    """One letter apart: probably a typing mistake, to be checked by a person."""
    ambiguous: list[Pair] = field(default_factory=list)
    """Several values fit equally well: one pair for each of them."""
    only_left: list[Any] = field(default_factory=list)
    only_right: list[Any] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        """True when each item of both lists has a sure partner."""
        return not (self.maybe or self.ambiguous or self.only_left or self.only_right)

    def translation(self) -> dict[Any, Any]:
        """Left value to right value, for the sure pairs. Handy to repair one of the lists."""
        table: dict[Any, Any] = {}
        for pair in self.equal + self.same_but:
            table.setdefault(pair.left_value, pair.right_value)
        return table

    def to_text(self, examples: int = 3) -> str:
        """The report. ``examples`` is the number of lines shown for each cause."""
        lines = [f"{len(self.equal)} equal"]
        groups: dict[tuple[str, ...], list[Pair]] = defaultdict(list)
        for pair in self.same_but:
            groups[tuple(dict.fromkeys(reason.rule for reason in pair.reasons))].append(pair)
        lines.append(f"{len(self.same_but)} the same, but not equal")
        for rules, pairs in sorted(groups.items(), key=lambda group: -len(group[1])):
            lines.append(f"  {' + '.join(rules)}: {len(pairs)}")
            lines += _some([f"    {pair}" for pair in pairs], examples, "    ")
        for title, some in (
            ("one letter apart, to be checked", self.maybe),
            ("possible pairs, several values fit", self.ambiguous),
        ):
            if some:
                lines.append(f"{len(some)} {title}")
                lines += _some([f"  {pair}" for pair in some], examples, "  ")
        for side, items in (("left", self.only_left), ("right", self.only_right)):
            lines.append(f"{len(items)} only on the {side}")
            lines += _some([f"  {short(item)}" for item in items], examples, "  ")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.to_text()


def _some(lines: list[str], limit: int, indent: str) -> list[str]:
    more = len(lines) - limit
    return lines[:limit] + ([f"{indent}... and {more} more"] if more > 0 else [])


def match(
    left: Iterable[Any],
    right: Iterable[Any],
    *,
    key: Callable[[Any], Any] | None = None,
    right_key: Callable[[Any], Any] | None = None,
    skip: Collection[str] = (),
) -> Matching:
    """Pair the items of two lists, also when their values are only the same "but".

    ``key`` gets the value to compare from an item (``right_key`` for the right list, when it is not
    the same). Several items can share one partner, as in a lookup table.
    """
    check_rules(skip)
    rules = frozenset(skip)
    result = Matching()
    lefts = _Side(left, key, rules)
    rights = _Side(right, right_key or key, rules)

    waiting = []
    for item, value in lefts.items:
        if value in rights.first:
            result.equal.append(Pair(item, rights.first[value], value, rights.value(value)))
        else:
            waiting.append((item, value))
    used = {pair.right_value for pair in result.equal}

    left_over = []
    for item, value in waiting:
        found = rights.closest(value)
        pairs = [Pair(item, rights.first[v], value, v, reasons) for v, reasons in found]
        used.update(pair.right_value for pair in pairs)
        if not pairs:
            left_over.append((item, value))
        (result.same_but if len(pairs) == 1 else result.ambiguous).extend(pairs)

    right_over = []
    for item, value in rights.items:
        if value in used:
            continue
        found = lefts.closest(value, swap=True)
        pairs = [Pair(lefts.first[v], item, v, value, reasons) for v, reasons in found]
        if not pairs:
            right_over.append((item, value))
        (result.same_but if len(pairs) == 1 else result.ambiguous).extend(pairs)

    typos = _typos({v for _, v in left_over}, {v for _, v in right_over}, rules)
    for item, value in left_over:
        if value in typos:
            other = typos[value]
            _, reasons = compare(value, other, rules)
            result.maybe.append(Pair(item, rights.first[other], value, other, reasons))
        else:
            result.only_left.append(item)
    paired = set(typos.values())
    result.only_right.extend(item for item, value in right_over if value not in paired)
    return result


class _Side:
    """One list, with an index of everything its values can stand for."""

    def __init__(
        self, items: Iterable[Any], key: Callable[[Any], Any] | None, skip: frozenset[str]
    ) -> None:
        self.skip = skip
        self.items = [(item, key(item) if key else item) for item in items]
        self.first: dict[Any, Any] = {}
        self.values: dict[Any, Any] = {}
        self.index: dict[Hashable, dict[Any, None]] = defaultdict(dict)
        for item, value in self.items:
            try:
                new = value not in self.first
            except TypeError:
                raise TypeError(
                    f"cannot match {short(value)}: use key= to choose the value to compare"
                ) from None
            if new:
                self.first[value] = item
                self.values[value] = value
                for name in _keys(value):
                    self.index[name][value] = None

    def value(self, value: Any) -> Any:
        return self.values[value]

    def closest(self, value: Any, swap: bool = False) -> list[tuple[Any, tuple[Reason, ...]]]:
        """The values that are the same "but", with the fewest reasons."""
        candidates = dict.fromkeys(
            other for name in _keys(value) for other in self.index.get(name, ())
        )
        found = []
        for other in candidates:
            pair = (other, value) if swap else (value, other)
            status, reasons = compare(*pair, self.skip)
            if status is Status.SAME_BUT:
                found.append((other, reasons))
        fewest = min((len(reasons) for _, reasons in found), default=0)
        return [(other, reasons) for other, reasons in found if len(reasons) == fewest]


def _keys(value: Any) -> set[Hashable]:
    """Two values that are the same "but" share at least one key."""
    names: set[Hashable] = set()
    if is_missing(value):
        names.add("missing")
        if not isinstance(value, str):
            return names
    plain = getattr(value, "value", value) if hasattr(type(value), "__members__") else value
    if isinstance(plain, bytes):
        plain = plain.decode("utf-8", "replace")
    if is_number(plain):
        names.update(("number", form) for form in _rounded(plain))
    elif isinstance(plain, date):
        names.add(("date", plain.date() if isinstance(plain, datetime) else plain))
    else:
        text = str(plain)
        names.update(("text", name) for name in text_keys(text))
        for number in _readings.numbers(text):
            names.update(("number", form) for form in _rounded(number))
        for day in _readings.dates(text):
            names.add(("date", day.date() if isinstance(day, datetime) else day))
    return names


def _rounded(number: Any) -> set[str]:
    """Numbers that differ by rounding share one of these, also at the limit between two."""
    try:
        value = float(number)
    except OverflowError:
        return {f"hash {hash(number)}"}  # too long to be written
    if abs(value) <= 1e-11:
        return {"0", f"{value:.8g}"}
    return {f"{value * (1 - 1e-9):.8g}", f"{value * (1 + 1e-9):.8g}"}


def _typos(left: set[Any], right: set[Any], skip: frozenset[str]) -> dict[Any, Any]:
    """Texts that are one letter apart, when each is the only choice of the other."""
    joined = RULE_SETS[0] - skip
    near: dict[str, set[Any]] = defaultdict(set)
    for value in right:
        for form in _shorter(value, joined):
            near[form].add(value)
    choices: dict[Any, set[Any]] = {}
    chosen: dict[Any, int] = defaultdict(int)
    for value in left:
        others = {o for form in _shorter(value, joined) for o in near.get(form, ())}
        choices[value] = {
            o for o in others if _one_letter_apart(fold(value, joined), fold(o, joined))
        }
        for other in choices[value]:
            chosen[other] += 1
    return {
        value: next(iter(others))
        for value, others in choices.items()
        if len(others) == 1 and chosen[next(iter(others))] == 1
    }


def _shorter(value: Any, rules: frozenset[str]) -> set[str]:
    """The text, and the text without each of its letters."""
    if not isinstance(value, str):
        return set()
    text = fold(value, rules)
    if not 5 <= len(text) <= 200:
        return set()
    return {text} | {text[:i] + text[i + 1 :] for i in range(len(text))}


def _common_start(first: str, second: str) -> int:
    for i, (one, other) in enumerate(zip(first, second, strict=False)):
        if one != other:
            return i
    return min(len(first), len(second))


def _one_letter_apart(first: str, second: str) -> bool:
    """One letter added, missing, replaced, or two swapped. Another digit is another value."""
    start = _common_start(first, second)
    first, second = first[start:], second[start:]
    end = _common_start(first[::-1], second[::-1])
    one, other = first[: len(first) - end], second[: len(second) - end]
    if any(c.isdigit() for c in one + other):
        return False
    return max(len(one), len(other)) <= 1 or (len(one) == 2 and one == other[::-1])
