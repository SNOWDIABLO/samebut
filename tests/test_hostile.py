"""Values made to be slow or to break something."""

import time

import pytest

from samebut import Status, _readings, _text, explain, match

RULES = [rule.fold for rule in _text.RULES]


@pytest.mark.parametrize(
    "piece", [".", "-", "1.", "1 ", "a ", "0", " ", "a.", "'", "1,", "\r", "Ã"]
)
@pytest.mark.parametrize("tail", ["", "1", "x1"])
def test_long_texts_stay_fast(piece, tail):
    text = piece * 50_000 + tail
    start = time.perf_counter()
    for read in [*RULES, _readings.numbers, _readings.dates]:
        read(text)
    assert time.perf_counter() - start < 5


def test_huge_numbers():
    huge = 10**5000
    assert "too long to show" in str(explain(huge, 5))
    assert match([huge], [huge]).complete
    assert "too long to show" in str(match([huge], ["5"]))


@pytest.mark.parametrize(
    ("before", "after"),
    [("...5", "...5"), ("a...5", "a 5"), ("a, b", "a b"), ("5...", "5"), ("...", "...")],
)
def test_punctuation(before, after):
    assert _text.without_punctuation(before) == after


def test_only_zeros():
    assert explain("000", "0").status is Status.SAME_BUT
