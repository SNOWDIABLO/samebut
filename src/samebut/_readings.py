"""The numbers and dates that a text can stand for."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal

CURRENCY = re.compile(r"^(?:[€$£¥]|EUR|USD|GBP|CHF)|(?:[€$£¥]|EUR|USD|GBP|CHF)$")
MISSING = {"", "none", "null", "nan", "n/a", "na", "nat", "<na>", "#n/a"}


def numbers(text: str) -> dict[Decimal, str]:
    """Each number the text can be, with a note when the text can be read in several ways."""
    text = CURRENCY.sub("", text.strip()).strip().replace("−", "-")
    if re.fullmatch(r"[+-]?\d+(\.\d+)?[eE][+-]?\d{1,3}", text, re.ASCII):
        return {Decimal(text): ""}
    text = re.sub(r"^([+-]?)\s+", r"\1", text)
    if text[:1] in ("+", "-"):  # -$5
        text = text[0] + CURRENCY.sub("", text[1:]).strip()
    elif text[-1:] == "-":  # 5-, as some accounting software writes it
        text = "-" + text[:-1]
    # Spaces and apostrophes are only ever used between groups of three digits.
    if re.match(r"^[+-]?\d{1,3}([\s'’]\d{3})+(?![\d\s'’])", text, re.ASCII):
        text = re.sub(r"[\s'’]", "", text)
        grouped = True
    else:
        grouped = False
    if not re.fullmatch(r"[+-]?\d*([.,]\d+)*", text, re.ASCII) or not any(map(str.isdigit, text)):
        return {}
    marks = re.findall(r"[.,]", text)
    if not marks:
        return {Decimal(text): ""}
    if len(marks) == 1:
        decimal = Decimal(text.replace(",", "."))
        whole = re.sub(r"[.,]", "", text)
        if not grouped and re.fullmatch(r"[+-]?[1-9]\d{0,2}[.,]\d{3}", text, re.ASCII):
            note = f"{text!r} can be read as {{}}"
            return {
                decimal: note.format(decimal),
                Decimal(whole): note.format(Decimal(whole)),
            }
        return {decimal: ""}
    last = marks[-1]
    if len(set(marks)) == 2 and marks.count(last) == 1:
        head, tail = text.rsplit(last, 1)
    elif len(set(marks)) == 1:
        head, tail = text, ""
    else:
        return {}
    if not re.fullmatch(r"[+-]?\d{1,3}([.,]\d{3})+", head, re.ASCII):
        return {}
    return {Decimal(re.sub(r"[.,]", "", head) + ("." + tail if tail else "")): ""}


def dates(text: str) -> dict[date, str]:
    """Each date the text can be. A ``datetime`` when the text has a time."""
    text = text.strip()
    if re.match(r"\d{4}-\d\d-\d\d", text, re.ASCII):
        try:
            if len(text) == 10:
                return {date.fromisoformat(text): ""}
            return {datetime.fromisoformat(text): ""}
        except ValueError:
            return {}
    if found := re.fullmatch(r"(\d{4})[/.](\d{1,2})[/.](\d{1,2})", text, re.ASCII):
        year, month, day = map(int, found.groups())
        return dict.fromkeys(_dates((year, month, day)), "")
    if found := re.fullmatch(r"(\d{1,2})([/.-])(\d{1,2})\2(\d{4})", text, re.ASCII):
        a, b, year = int(found[1]), int(found[3]), int(found[4])
        day_first, month_first = _dates((year, b, a)), _dates((year, a, b))
        if a == b or not (day_first and month_first):
            return dict.fromkeys(day_first + month_first, "")
        return {
            day_first[0]: f"{text!r} is read with the day first",
            month_first[0]: f"{text!r} is read with the month first",
        }
    return {}


def _dates(parts: tuple[int, int, int]) -> list[date]:
    try:
        return [date(*parts)]
    except ValueError:
        return []
