"""Checks on thousands of texts made at random (always the same ones)."""

import random

import samebut
from samebut import Status, _text, explain, match

PIECES = [
    "Paul", "paul", "Zoé", "zoe", "É", "É", " ", "  ", "\xa0", "\t", "\r\n", "\n", "\u200b",
    "\ufeff", "’", "'", "–", "-", ".", ",", "/", "0", "00", "1", "12", "1234", "56", "ﬁ", "fi",
    "\u0410", "A", "ß", "ss", "²", "Ã©", "é", "%", "+", "€", "None", "e", "2026", "x",
]  # fmt: skip
CHANGES = [
    str.upper,
    str.lower,
    lambda s: s + " ",
    lambda s: s.replace(" ", "\xa0"),
    lambda s: s.replace("é", "e"),
    lambda s: s.replace(".", ","),
    lambda s: s.replace("-", ""),
    lambda s: "\u200b" + s,
    lambda s: s.replace(" ", ""),
    lambda s: " ".join(reversed(s.split())),
    lambda s: s,
]


def texts(count):
    chance = random.Random(7)
    for _ in range(count):
        first = "".join(chance.choices(PIECES, k=chance.randint(1, 5)))
        second = first
        for _ in range(chance.randint(1, 3)):
            second = chance.choice(CHANGES)(second)
        yield first, second


def test_reasons_are_enough_and_none_is_superfluous():
    checked = 0
    for first, second in texts(5000):
        reasons = _text.compare_texts(first, second, ())
        if first == second or not reasons:
            continue
        checked += 1
        rules = {reason.rule for reason in reasons}
        assert _text.fold(first, rules) == _text.fold(second, rules)
        for rule in rules:
            fewer = rules - {rule}
            assert _text.fold(first, fewer) != _text.fold(second, fewer), (first, second, rules)
    assert checked > 2000


def test_the_order_of_the_two_values_does_not_matter():
    for first, second in texts(5000):
        one, other = explain(first, second), explain(second, first)
        assert (one.status, one.rules) == (other.status, other.rules), (first, second)


def test_match_finds_everything_that_explain_finds():
    values = list(texts(3000))
    values += [(a, b) for a in ("12", "0.3", "1,5", "2026-01-01") for b in (12, 0.1 + 0.2, 1.5)]
    chance = random.Random(3)
    values += [(x := chance.random(), x * (1 + chance.uniform(-9e-10, 9e-10))) for _ in range(3000)]
    seen = 0
    for first, second in values:
        found = match([first], [second])
        status = explain(first, second).status
        seen += status is Status.SAME_BUT
        assert bool(found.equal) == (status is Status.EQUAL)
        assert bool(found.same_but) == (status is Status.SAME_BUT), (first, second)
    assert seen > 3000


def test_messages_name_the_right_side():
    assert "the second has NO-BREAK SPACE at character 2" in str(samebut.explain("a b", "a\xa0b"))
    assert "the first was saved in UTF-8" in str(samebut.explain("CafÃ©", "Café"))
    assert "Windows (\\r\\n) vs Unix (\\n)" in str(samebut.explain("a\r\nb", "a\nb"))
    assert "3 spaces at the end" in str(samebut.explain("a   ", "a"))
    assert "and 1 more" in str(samebut.explain("a\tb\tc\td", "a b c d"))
