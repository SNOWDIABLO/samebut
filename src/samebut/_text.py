"""Rules that make two texts equal, from the most harmless to the loosest."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Collection
from dataclasses import dataclass

from ._report import Reason, short

QUOTES = {ord(c): "'" for c in "‘’‚‛′`´ʼ"} | {ord(c): '"' for c in "“”„‟″«»"}
DASHES = {ord(c): "-" for c in "‐‑‒–—―−﹣-"}
# Letters of other alphabets that are drawn like a Latin letter.
LOOKALIKES = str.maketrans(
    "АВЕКМНОРСТХУІЈЅаеорсухіјѕԁ" + "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧο",
    "ABEKMHOPCTXYIJSaeopcyxijsd" + "ABEZHIKMNOPTYXo",
)
UNSPLIT = str.maketrans(
    {"ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D"}
    | {"æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ı": "i"}
)
# A mark followed by a digit can carry a value (-5, .5), unless it follows a letter (A-5).
_MARKS = r"[-.,;:!?'\"_/()\[\]&]"
PUNCTUATION = re.compile(rf"(?<!{_MARKS}){_MARKS}++(?!\d)|(?<=[^\W\d_]){_MARKS}++")
# The minus sign of an amount, before (-$5, - 120) or after it (120-), is not punctuation.
# After a word, a dash with a space on each side only separates (Menu - $5).
_CURRENCY = r"(?:[a-z]{0,3}[$£¥\u20a0-\u20cf]|eur|usd|gbp|chf)"
MINUS = re.compile(
    rf"(?<!\w)-(?={_CURRENCY}\s*\d)|(?<!\w)(?<!\w\s)-(?=\s+{_CURRENCY}\s*\d)", re.IGNORECASE
)
SIGNED = re.compile(
    rf"-\s*\d[\d\s.,']*{_CURRENCY}?|{_CURRENCY}?\s*\d[\d\s.,']*-\s*{_CURRENCY}?", re.IGNORECASE
)
# A small 2 is not a 2: 5² is not 52.
RAISED = ("<super>", "<sub>", "<fraction>")


def is_hidden(char: str) -> bool:
    """True for a character that takes no room on screen."""
    if char in "\t\n\r\v\f\x1c\x1d\x1e\x1f\x85":
        return False
    return unicodedata.category(char) in ("Cf", "Cc") or "\ufe00" <= char <= "\ufe0f"


def repair(text: str) -> str:
    """Undo UTF-8 text that was read as Windows-1252 ("CafÃ©")."""
    if not any(c in text for c in "ÃÂâð"):
        return text
    for encoding in ("cp1252", "latin-1"):
        try:
            return text.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
    return text


def without_special_forms(text: str) -> str:
    """Wide letters, ligatures and the like, turned into ordinary letters."""
    return "".join(
        c if unicodedata.decomposition(c).startswith(RAISED) else unicodedata.normalize("NFKC", c)
        for c in text
    )


def without_accents(text: str) -> str:
    """Only the marks of European alphabets: in others, a mark can make another letter."""
    split = unicodedata.normalize("NFD", text.translate(UNSPLIT))
    return unicodedata.normalize("NFC", "".join(c for c in split if not "\u0300" <= c <= "\u036f"))


def without_digit_separators(text: str) -> str:
    """Phone numbers, IBAN, card numbers: digits cut in groups by one kind of separator."""
    marks = re.findall(r"(?<=\w)[ .-](?=\w)", text)
    if len(set(marks)) != 1 or sum(c.isdigit() for c in text) < 8:
        return text
    if not re.fullmatch(r"\+?[A-Za-z0-9 .-]+", text) or sum(c.isalpha() for c in text) > 4:
        return text
    if re.fullmatch(r"\d{1,4}([ .-])\d{1,2}\1\d{1,4}", text):  # a date
        return text
    if marks[0] == "." and len(marks) in (1, 3):  # a decimal number, an IP address
        return text
    return text.replace(marks[0], "")


def without_punctuation(text: str) -> str:
    if "-" in text:
        if SIGNED.fullmatch(text):
            return text.rstrip(" .,'")
        text = MINUS.sub("\0", text)
    stripped = " ".join(PUNCTUATION.sub(" ", text).split())
    return (stripped or text).replace("\0", "-")


def sorted_words(text: str) -> str:
    words = text.split()
    if sum(any(map(str.isdigit, word)) for word in words) > 1:  # "1 2" is not "2 1"
        return text
    return " ".join(sorted(words))


@dataclass(frozen=True)
class Rule:
    name: str
    fold: Callable[[str], str]
    message: str


def unix_lines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def without_hidden(text: str) -> str:
    return "".join(c for c in text if not is_hidden(c))


def plain_spaces(text: str) -> str:
    return "".join(" " if c.isspace() else c for c in text)


def single_spaces(text: str) -> str:
    return re.sub(r"(?<=\S) {2,}(?=\S)", " ", text)


def without_leading_zeros(text: str) -> str:
    return (text.lstrip("0") or "0") if text.isdecimal() else text


def joined_words(text: str) -> str:
    """Snow Diablo is SnowDiablo, but 1 2 is not 12."""
    return re.sub(r"(?<!\d) | (?!\d)", "", text)


RULES = (
    Rule("encoding", repair, "was saved in UTF-8 and read as Windows-1252"),
    Rule("line_endings", unix_lines, "line endings are different"),
    Rule("unicode_form", lambda s: unicodedata.normalize("NFC", s), "accents are stored in 2 ways"),
    Rule("hidden", without_hidden, "hidden characters are different"),
    Rule("space_kind", plain_spaces, "kinds of space are different"),
    Rule("edge_spaces", str.strip, "spaces around are different"),
    Rule("repeated_spaces", single_spaces, "repeated spaces are different"),
    Rule("quotes", lambda s: s.translate(QUOTES), "quotes are different"),
    Rule("dashes", lambda s: s.translate(DASHES), "dashes are different"),
    Rule("compatibility", without_special_forms, "special forms of letters are different"),
    Rule("lookalike", lambda s: s.translate(LOOKALIKES), "letters of another alphabet are used"),
    Rule("case", str.casefold, "upper and lower case is different"),
    Rule("accents", without_accents, "accents are different"),
    Rule("digit_groups", without_digit_separators, "digits are grouped differently"),
    Rule("leading_zeros", without_leading_zeros, "one has zeros at the start"),
    Rule("punctuation", without_punctuation, "punctuation is different"),
    Rule("word_order", sorted_words, "word order is different"),
    Rule("spacing", joined_words, "spaces between words are different"),
)
NAMES = tuple(rule.name for rule in RULES)


def fold(text: str, rules: Collection[str]) -> str:
    for rule in RULES:
        if rule.name in rules:
            text = rule.fold(text)
    return text


# Joining words and sorting words cannot be used together.
RULE_SETS = (frozenset(NAMES) - {"word_order"}, frozenset(NAMES) - {"spacing"})


def text_keys(text: str) -> set[str]:
    return {fold(text, rules) for rules in RULE_SETS}


def compare_texts(first: str, second: str, skip: Collection[str]) -> tuple[Reason, ...] | None:
    """The reasons that are enough to make both equal, none of them superfluous.

    Reasons without a skipped rule are preferred. The caller has to check.
    """
    answer = None
    for rules in RULE_SETS:
        needed = _useful(first, second, rules)
        if needed is None:
            continue
        for rule in reversed(RULES):  # let go of the loosest first
            fewer = needed - {rule.name}
            if fewer != needed and fold(first, fewer) == fold(second, fewer):
                needed = fewer
        answer = tuple(
            Reason(rule.name, _describe(rule, first, second))
            for rule in RULES
            if rule.name in needed
        )
        if not needed.intersection(skip):
            break
    return answer


def _useful(first: str, second: str, rules: Collection[str]) -> frozenset[str] | None:
    """The rules that change one of the texts, or None if they stay different."""
    useful = set()
    for rule in RULES:
        if rule.name in rules:
            folded = rule.fold(first), rule.fold(second)
            if folded != (first, second):
                useful.add(rule.name)
            first, second = folded
    return frozenset(useful) if first == second else None


def _describe(rule: Rule, first: str, second: str) -> str:
    sides = [("the first", first), ("the second", second)]
    if rule.name == "encoding":
        side, text = next((side, text) for side, text in sides if repair(text) != text)
        return f"{side} {rule.message}: it should be {short(repair(text))}"
    if rule.name == "line_endings":
        kinds = [_line_endings(text) for _, text in sides]
        return "line endings: " + " vs ".join(kinds) if kinds[0] != kinds[1] else rule.message
    if rule.name == "unicode_form":
        return "the accents look the same but are stored in two ways (NFC and NFD)"
    if rule.name == "edge_spaces":
        found = [f"{side} has {_edges(text)}" for side, text in sides if text != text.strip()]
        return "; ".join(found) or rule.message
    wanted = {
        "hidden": is_hidden,
        "space_kind": lambda c: c.isspace() and c != " ",
        "quotes": lambda c: ord(c) in QUOTES,
        "dashes": lambda c: ord(c) in DASHES,
        "compatibility": lambda c: rule.fold(c) != c,
        "lookalike": lambda c: ord(c) in LOOKALIKES,
    }.get(rule.name)
    if wanted is None:
        return rule.message
    places = [
        f"{side} has {_places(text, wanted)}" for side, text in sides if any(map(wanted, text))
    ]
    return "; ".join(places) or rule.message


def _line_endings(text: str) -> str:
    if "\r\n" in text:
        return "Windows (\\r\\n)"
    return "old Mac (\\r)" if "\r" in text else "Unix (\\n)"


def name_of(char: str) -> str:
    names = {"\t": "TAB", "\n": "LINE FEED", "\r": "CARRIAGE RETURN", " ": "space"}
    return names.get(char) or unicodedata.name(char, f"U+{ord(char):04X}")


def _places(text: str, wanted: Callable[[str], bool]) -> str:
    found = [(i, c) for i, c in enumerate(text, 1) if wanted(c)]
    where = ", ".join(f"{name_of(c)} at character {i}" for i, c in found[:2])
    return where + (f" and {len(found) - 2} more" if len(found) > 2 else "")


def _edges(text: str) -> str:
    if not text.strip():
        return "only spaces"
    start = text[: len(text) - len(text.lstrip())]
    end = text[len(text.rstrip()) :]
    return " and ".join(
        f"{_count(part)} at the {place}" for part, place in ((start, "start"), (end, "end")) if part
    )


def _count(part: str) -> str:
    kinds = " + ".join(dict.fromkeys(name_of(c) for c in part))
    if len(part) == 1:
        return f"a {kinds}"
    return f"{len(part)} spaces" if kinds == "space" else f"{len(part)} characters ({kinds})"
