import enum
import math
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from fractions import Fraction
from pathlib import PurePosixPath

import pytest

import samebut
from samebut import Status, explain


class Color(enum.Enum):
    RED = "red"


@dataclass
class Person:
    name: str
    age: object


SAME = [
    ("Paul ", "Paul", ["edge_spaces"]),
    ("Paul\n", "Paul", ["edge_spaces"]),
    ("Paul\xa0", "paul", ["edge_spaces", "case"]),
    ("a\xa0b", "a b", ["space_kind"]),
    ("a  b", "a b", ["repeated_spaces"]),
    ("caf\u00e9", "cafe\u0301", ["unicode_form"]),
    ("CafÃ©", "Café", ["encoding"]),
    ("itâ€™s", "it’s", ["encoding"]),
    ("a\u200bb", "ab", ["hidden"]),
    ("\ufeffname", "name", ["hidden"]),
    ("a\r\nb", "a\nb", ["line_endings"]),
    ("\u0410lice", "Alice", ["lookalike"]),
    ("l’été", "l'été", ["quotes"]),
    ("2024–25", "2024-25", ["dashes"]),
    ("ﬁn", "fin", ["compatibility"]),
    ("Zoé", "zoe", ["case", "accents"]),
    ("Łódź", "Lodz", ["accents"]),
    ("Straße", "STRASSE", ["case"]),
    ("Dupont, Jean", "Jean Dupont", ["punctuation", "word_order"]),
    ("Snow Diablo", "SnowDiablo", ["spacing"]),
    ("don't", "dont", ["punctuation", "spacing"]),
    ("01234", "1234", ["leading_zeros"]),
    ("06 12 34 56 78", "0612345678", ["digit_groups"]),
    ("06.12.34.56.78", "06 12 34 56 78", ["digit_groups"]),
    ("FR76 3000 1234", "FR7630001234", ["digit_groups"]),
    ("1 234,50 €", "1234.5", ["number_format"]),
    ("1,234.50", "1.234,50", ["number_format"]),
    ("1e3", "1000", ["number_format"]),
    ("25/12/2026", "2026-12-25", ["date_format"]),
    ("03/04/2026", "03-04-2026", ["date_format"]),
    ("None", "", ["missing"]),
    ("NA", "na", ["case"]),
    (None, "N/A", ["missing"]),
    (math.nan, math.nan, ["missing"]),
    (None, math.nan, ["missing"]),
    ("12", 12, ["type"]),
    ("0.1", 0.1, ["type"]),
    ("1,234", 1.234, ["type"]),
    ("1,234", 1234, ["type"]),
    ("True", True, ["type"]),
    ("0.5", Fraction(1, 2), ["type"]),
    ("0.50", Decimal("0.5"), ["type"]),
    ("1e3", 1000, ["type"]),
    (b"abc", "ABC", ["type", "case"]),
    (Color.RED, "Red", ["type", "case"]),
    (uuid.UUID(int=10), str(uuid.UUID(int=10)).upper(), ["type", "case"]),
    (PurePosixPath("/a/b"), "/a/b", ["type"]),
    (0.1 + 0.2, 0.3, ["rounding"]),
    (2**60 + 1, float(2**60), ["rounding"]),
    (Decimal("1e40"), 1e40, ["rounding"]),
    ("-$5.00", -5, ["type"]),
    ("120-", -120, ["type"]),
    ("- Paul", "Paul", ["punctuation"]),
    ("Menu - $5", "Menu: $5", ["punctuation"]),
    ("-5.", "-5", ["punctuation"]),
    (1e16, 1e16 + 2, ["rounding"]),
    (Decimal("0.1"), 0.1, ["rounding"]),
    (Fraction(1, 3), 1 / 3, ["rounding"]),
    (date(2026, 1, 1), datetime(2026, 1, 1), ["date_time"]),
    (datetime(2026, 1, 1), datetime(2026, 1, 1, tzinfo=UTC), ["date_time"]),
    (datetime(2026, 1, 1, 0, 0, 0, 5), datetime(2026, 1, 1), ["date_time"]),
    ("2026-01-01", date(2026, 1, 1), ["type"]),
    ("2026-01-01T10:00:00Z", datetime(2026, 1, 1, 10), ["type", "date_time"]),
    ([1, 2, 3], [3, 1, 2], ["order"]),
    ((1, 2), [1, 2], ["type"]),
    ({1: "a"}, {"1": "a "}, ["type", "edge_spaces"]),
    ({"n": ["Paul "]}, {"n": ["Paul"]}, ["edge_spaces"]),
    (Person("Paul", "3"), Person("Paul", 3), ["type"]),
]

DIFFERENT = [
    ("-5", "5"),
    (".5", "5"),
    ("(5)", "5"),
    ("5%", "5"),
    ("5²", "52"),
    ("1.5", "15"),
    ("1.5", "1.6"),
    ("1234567.89", "123456789"),
    ("12 5", "125"),
    ("2-1", "21"),
    ("10:30", "1030"),
    ("1 2", "2 1"),
    ("room 5 floor 3", "room 3 floor 5"),
    ("192.168.1.12", "192.168.11.2"),
    ("1/12/2026", "11/2/2026"),
    ("03/04/2026", "04/03/2026"),
    ("31/02/2026", "2026-02-31"),
    ("2026-02-31", "2026-03-03"),
    ("INV-1001", "INV-1002"),
    ("?", "!"),
    ("C", "C++"),
    ("A+", "A-"),
    ("が", "か"),
    ("abc", "abcd"),
    ("", "a"),
    ("x", 5),
    ("5.5", 5),
    ("3017620422003", 3017620422010),
    (3017620422003, 3017620422010.0),
    ("12345678901234567891", 12345678901234567890),
    (Decimal("1e40"), Decimal("1e40") + Decimal("1e20")),
    (10_000_000_000.10, 10_000_000_000.20),
    ("-$5.00", "$5.00"),
    ("-$5.00", 5),
    ("−$5", "$5"),
    ("Refund -$5.00", "Refund $5.00"),
    ("Total: - $5", "Total: $5"),
    (1e16, 1e16 + 1000),
    ("- 120", "120"),
    ("120-", "120"),
    ("120,00- €", "120,00 €"),
    ("1e999", 5),
    ("1e999", 1.5),
    ("1", True),
    ("text", None),
    ("[1]", [1]),
    (b"\xff", "a"),
    (Color.RED, "blue"),
    (1, 2),
    (2**60, 2**60 + 1),
    (10**400, 1.5),
    (math.inf, -math.inf),
    (1.0, 1.0001),
    (date(2026, 1, 1), datetime(2026, 1, 1, 1)),
    (datetime(2026, 1, 1), datetime(2026, 1, 1, 0, 0, 1)),
    (datetime(2026, 1, 1), 5),
    ([1], [1, 2]),
    ([1, 1, 2], [1, 2, 2]),
    ({1}, {2}),
    ({"a": 1}, {"b": 1}),
    ({"a": 1}, {"a": 2}),
    (object(), object()),
    (object(), "object"),
]


@pytest.mark.parametrize(("first", "second", "rules"), SAME)
def test_same_but(first, second, rules):
    for pair in ((first, second), (second, first)):
        found = explain(*pair)
        assert found.status is Status.SAME_BUT, found
        assert list(found.rules) == rules
        assert all(reason.message for reason in found.reasons)


@pytest.mark.parametrize(("first", "second", "rules"), SAME)
def test_a_skipped_rule_makes_a_real_difference(first, second, rules):
    for rule in rules:
        assert explain(first, second, skip=[rule]).status is Status.DIFFERENT


@pytest.mark.parametrize(("first", "second"), DIFFERENT)
def test_different(first, second):
    for pair in ((first, second), (second, first)):
        found = explain(*pair)
        assert found.status is Status.DIFFERENT, found
        assert found.reasons


@pytest.mark.parametrize("value", ["a", "", 1, None, [1], {"a": [1]}, 1.5, object()])
def test_equal(value):
    found = explain(value, value)
    assert found.status is Status.EQUAL
    assert found.reasons == ()


def test_equal_follows_python():
    assert explain(1, 1.0).status is Status.EQUAL
    assert explain(True, 1).status is Status.EQUAL


def test_text():
    assert str(explain("Paul ", "paul")) == (
        "'Paul ' and 'paul' are the same, but:\n"
        "- the first has a space at the end\n"
        "- upper and lower case is different"
    )
    assert str(explain("a", "a")) == "'a' and 'a' are equal."
    assert str(explain("ab", "ac")) == (
        "'ab' and 'ac' are different:\n- first difference at character 2: 'b' vs 'c'"
    )


def test_place_of_a_reason():
    found = explain({"people": [{"name": "Paul "}]}, {"people": [{"name": "Paul"}]})
    assert found.reasons[0].path == "['people'][0]['name']"
    assert str(found.reasons[0]) == "at ['people'][0]['name']: the first has a space at the end"


def test_real_and_small_differences_together():
    found = explain({"a": "x ", "b": 1}, {"a": "x", "b": 2})
    assert found.status is Status.DIFFERENT
    assert found.rules == ("edge_spaces", "different")


def test_unknown_rule():
    with pytest.raises(ValueError, match="unknown rule 'cas'"):
        explain("a", "b", skip=["cas"])
    with pytest.raises(TypeError, match="list"):
        explain("a", "b", skip="case")


def test_values_that_cannot_be_compared():
    class Table:
        def __eq__(self, other):
            return self

        def __bool__(self):
            raise ValueError("ambiguous")

    assert "cannot be compared" in str(explain(Table(), Table()))


def test_every_text_rule_is_listed():
    assert {"case", "accents", "type", "missing", "order"} <= set(samebut.RULES)
    assert len(set(samebut.RULES)) == len(samebut.RULES)
