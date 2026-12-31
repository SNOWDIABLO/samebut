"""Why are two values not equal?"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Collection, Mapping, Sequence, Set
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum
from fractions import Fraction
from numbers import Integral, Real

from . import _readings
from ._report import Explanation, Reason, Status, short
from ._text import NAMES, compare_texts, name_of

VALUE_RULES = ("missing", "type", "number_format", "rounding", "date_format", "date_time", "order")
ALL_RULES = NAMES + VALUE_RULES
Reasons = tuple[Reason, ...]
Verdict = tuple[Status, Reasons]
EQUAL: Verdict = (Status.EQUAL, ())


def explain(first: object, second: object, *, skip: Collection[str] = ()) -> Explanation:
    """Say why ``first`` and ``second`` are not equal.

    ``skip`` takes names of rules (see :data:`samebut.RULES`). A difference they cover
    is then a real difference: with ``skip=["case"]``, ``"a"`` and ``"A"`` are different.
    """
    check_rules(skip)
    status, reasons = compare(first, second, frozenset(skip))
    return Explanation(first, second, status, reasons)


def check_rules(skip: Collection[str]) -> None:
    if isinstance(skip, str):
        raise TypeError(f"skip must be a list of rules, such as [{skip!r}]")
    if unknown := sorted(set(skip) - set(ALL_RULES)):
        raise ValueError(f"unknown rule {unknown[0]!r}, choose from: {', '.join(ALL_RULES)}")


def compare(first: object, second: object, skip: frozenset[str]) -> Verdict:
    if first is second and not is_nan(first):
        return EQUAL
    try:
        if first == second:
            return EQUAL
    except Exception:  # arrays and tables do not answer with True or False
        return different(f"{kind(first)} and {kind(second)} cannot be compared with ==")
    found = _same(first, second, skip)
    if found is not None:
        reasons = tuple(dict.fromkeys(found))
        if not skip.intersection(reason.rule for reason in reasons):
            return Status.SAME_BUT, reasons
    return _inside(first, second, skip) or different(_why_different(first, second))


def different(message: str) -> Verdict:
    return Status.DIFFERENT, (Reason("different", message),)


def is_nan(value: object) -> bool:
    return is_number(value) and value != value


def is_missing(value: object) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in _readings.MISSING
    # The missing values of pandas are not equal to themselves, or say so with their name.
    return value is None or is_nan(value) or type(value).__name__ in ("NaTType", "NAType")


def is_number(value: object) -> bool:
    return isinstance(value, Real | Decimal) and not isinstance(value, bool)


def kind(value: object) -> str:
    if isinstance(value, bool):
        return "True/False"
    if isinstance(value, str):
        return "text"
    if is_number(value):
        return "a number"
    if isinstance(value, bytes | bytearray):
        return "bytes"
    name = type(value).__name__
    return f"{'an' if name[0] in 'aeioAEIO' else 'a'} {name}"


def _types(first: object, second: object) -> Reason:
    return Reason("type", f"the first is {kind(first)}, the second is {kind(second)}")


def _same(first: object, second: object, skip: frozenset[str]) -> Reasons | None:
    """The reasons, if both stand for the same thing."""
    texts = isinstance(first, str) and isinstance(second, str)
    if texts and (reasons := compare_texts(str(first), str(second), skip)) is not None:
        return reasons
    if is_missing(first) and is_missing(second):
        if is_nan(first) and is_nan(second):
            return (Reason("missing", "both are NaN, and NaN is never equal to itself"),)
        return (Reason("missing", "they are two ways to say that there is no value"),)
    if texts:
        return _same_number_texts(str(first), str(second)) or _same_date_texts(
            str(first), str(second)
        )
    if is_number(first) and is_number(second):
        return _same_numbers(first, second)
    if isinstance(first, date) and isinstance(second, date):
        return _same_dates(first, second)
    for one, other in ((first, second), (second, first)):
        converted = one
        if isinstance(one, Enum) and not isinstance(other, Enum):
            converted = one.value
        elif isinstance(one, bytes | bytearray) and isinstance(other, str):
            try:
                converted = one.decode("utf-8")
            except UnicodeDecodeError:
                return None
        if converted is not one:
            pair = (converted, other) if one is first else (other, converted)
            status, reasons = compare(*pair, skip)
            return None if status is Status.DIFFERENT else (_types(first, second), *reasons)
    if isinstance(first, str):
        return _same_as_text(first, second, first, second, skip)
    if isinstance(second, str):
        return _same_as_text(first, second, second, first, skip)
    return None


def _same_number_texts(first: str, second: str) -> Reasons | None:
    ones, others = _readings.numbers(first), _readings.numbers(second)
    for value in ones:
        if value in others:
            note = ones[value] or others[value]
            message = f"the same number, {value}, is written in two ways"
            return (Reason("number_format", message + (f" ({note})" if note else "")),)
    return None


def _same_date_texts(first: str, second: str) -> Reasons | None:
    ones, others = _readings.dates(first), _readings.dates(second)
    if len(ones) > 1 and len(others) > 1:  # both unclear: read them in the same way
        ones, others = dict([*ones.items()][:1]), dict([*others.items()][:1])
    for day, note in ones.items():
        for other, other_note in others.items():
            more = () if day == other else _same_dates(day, other)
            if more is not None:
                note = note or other_note
                message = f"the same date, {day}, is written in two ways"
                return (Reason("date_format", message + (f" ({note})" if note else "")), *more)
    return None


def _same_numbers(first: object, second: object) -> Reasons | None:
    if isinstance(first, Integral) and isinstance(second, Integral):
        return None
    try:
        one, other = float(first), float(second)  # type: ignore[arg-type]
    except OverflowError:
        return None
    if not math.isfinite(one) or not math.isfinite(other):
        return None
    # Two different whole numbers (barcodes, identifiers) are never a rounding,
    # but from 2**53 every float is whole: two floats say nothing there.
    whole = one.is_integer() and other.is_integer()
    if isinstance(first, float) and isinstance(second, float) and abs(one) >= 2**53:
        whole = False
    if whole and (one != other or (_is_exact(first) and _is_exact(second))):
        return None
    room = max(1e-3, 8 * math.ulp(one))  # a billion and one cent is not a billion
    if abs(one - other) <= room and math.isclose(one, other, rel_tol=1e-9, abs_tol=1e-12):
        gap = f"{abs(one - other):.1g}" if one != other else "a tiny bit"
        return (Reason("rounding", f"rounding of decimal numbers, they are {gap} apart"),)
    return None


def _is_exact(number: object) -> bool:
    return isinstance(number, Integral | Decimal | Fraction)


def _same_dates(first: date, second: date) -> Reasons | None:
    if not (isinstance(first, datetime) and isinstance(second, datetime)):
        for one, other in ((first, second), (second, first)):
            if isinstance(one, datetime) and one.replace(tzinfo=None) == datetime(
                other.year, other.month, other.day
            ):
                message = "one is a date, the other is the same day at midnight"
                return (Reason("date_time", message),)
        return None
    reasons = []
    if (first.tzinfo is None) != (second.tzinfo is None):
        message = "the clock time is the same, but only one has a time zone"
        reasons.append(Reason("date_time", message))
        first, second = first.replace(tzinfo=None), second.replace(tzinfo=None)
    if first != second:
        if abs(first - second) >= timedelta(seconds=1) or first.second != second.second:
            return None
        reasons.append(Reason("date_time", "they differ by a fraction of a second"))
    return tuple(reasons)


def _as(model: object, number: Decimal) -> object:
    """The number in the type of ``model``: "0.1" is exactly what 0.1 is made from."""
    if isinstance(model, Integral):  # also the integers of numpy
        return int(number) if number == number.to_integral_value() else None
    if isinstance(model, Decimal | Fraction):
        return type(model)(number)
    return type(model)(float(number))  # type: ignore[call-arg]


def _same_as_text(
    first: object, second: object, text: str, value: object, skip: frozenset[str]
) -> Reasons | None:
    types = _types(first, second)
    if isinstance(value, bool):
        return (types,) if text.strip().lower() == str(value).lower() else None
    if is_number(value):
        for number, note in _readings.numbers(text).items():
            more = () if _as(value, number) == value else _same_numbers(number, value)
            if more is not None:
                return (types, Reason("type", note), *more) if note else (types, *more)
        return None
    if isinstance(value, date):
        for day, note in _readings.dates(text).items():
            more = () if day == value else _same_dates(day, value)
            if more is not None:
                return (types, Reason("type", note), *more) if note else (types, *more)
        return None
    if value is None or isinstance(value, Mapping | Sequence | Set | bytes | bytearray):
        return None
    if type(value).__str__ is object.__str__:
        return None
    reasons = () if str(value) == text else compare_texts(text, str(value), skip)
    return None if reasons is None else (types, *reasons)


def _inside(first: object, second: object, skip: frozenset[str]) -> Verdict | None:
    """Look into containers of the same kind."""
    parts: list[tuple[str, object, object]]
    reasons: list[Reason] = []
    if isinstance(first, Mapping) and isinstance(second, Mapping):
        parts = [(f"[{key!r}]", first[key], second[key]) for key in first if key in second]
        alone = [key for key in first if key not in second]
        others = [key for key in second if key not in first]
        for key in alone:
            # 1 and "1": JSON turns the keys into texts.
            found = [(k, *compare(key, k, skip)) for k in others] if len(others) <= 100 else []
            close = [(k, why) for k, status, why in found if status is Status.SAME_BUT]
            if len(close) != 1:
                reasons.append(Reason("different", f"only the first has the key {short(key)}"))
                continue
            other, why = close[0]
            others.remove(other)
            pair = f"key {short(key)} and key {short(other)}: "
            reasons += [Reason(reason.rule, pair + reason.message) for reason in why]
            parts.append((f"[{key!r}]", first[key], second[other]))
        reasons += [
            Reason("different", f"only the second has the key {short(key)}") for key in others
        ]
    elif isinstance(first, list | tuple) and isinstance(second, list | tuple):
        if type(first) is not type(second):
            reasons.append(_types(first, second))
        if len(first) != len(second):
            return different(f"the first has {len(first)} items, the second has {len(second)}")
        parts = [(f"[{i}]", a, b) for i, (a, b) in enumerate(zip(first, second, strict=True))]
        if "order" not in skip and any(a != b for _, a, b in parts) and _same_items(first, second):
            return Status.SAME_BUT, (*reasons, Reason("order", "the items are in another order"))
    elif isinstance(first, Set) and isinstance(second, Set):
        for owner, items in (("first", first - second), ("second", second - first)):
            reasons += [
                Reason("different", f"only the {owner} has {short(item)}")
                for item in sorted(items, key=repr)
            ]
        return Status.DIFFERENT, tuple(reasons)
    elif dataclasses.is_dataclass(first) and type(first) is type(second):
        names = [field.name for field in dataclasses.fields(first) if field.compare]
        parts = [(f".{name}", getattr(first, name), getattr(second, name)) for name in names]
    else:
        return None
    for path, one, other in parts:
        _, why = compare(one, other, skip)
        reasons += [dataclasses.replace(reason, path=path + reason.path) for reason in why]
    if not reasons:
        return None
    if any(reason.rule == "different" or reason.rule in skip for reason in reasons):
        return Status.DIFFERENT, tuple(reasons)
    return Status.SAME_BUT, tuple(reasons)


def _same_items(first: Sequence[object], second: Sequence[object]) -> bool:
    left = list(second)
    if len(left) > 1000:
        try:
            return sorted(first) == sorted(second)  # type: ignore[type-var]
        except TypeError:
            return False
    for item in first:
        if item not in left:
            return False
        left.remove(item)
    return True


def _why_different(first: object, second: object) -> str:
    if isinstance(first, str) and isinstance(second, str):
        for i, (a, b) in enumerate(zip(first, second, strict=False), 1):
            if a != b:
                return f"first difference at character {i}: {_show(a)} vs {_show(b)}"
        longer, name = (first, "first") if len(first) > len(second) else (second, "second")
        rest = longer[min(len(first), len(second)) :]
        return f"the {name} goes on with {short(rest)}"
    if type(first) is not type(second) and not (is_number(first) and is_number(second)):
        return f"the first is {kind(first)}, the second is {kind(second)}"
    return "the values are not the same"


def _show(char: str) -> str:
    return repr(char) if char.isascii() and char.isprintable() else f"{char!r} ({name_of(char)})"
