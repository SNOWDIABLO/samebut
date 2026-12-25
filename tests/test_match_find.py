import time

import pytest

from samebut import find, match


def test_every_group():
    found = match(
        ["Paul", "zoé ", "Mathilde", "Nobody", "Ann"],
        ["Paul", "Zoé", "Matilde", "Somebody", "ann", "ANN"],
    )
    assert [p.right for p in found.equal] == ["Paul"]
    assert [(p.left, p.right) for p in found.same_but] == [("zoé ", "Zoé")]
    assert [(p.left, p.right) for p in found.maybe] == [("Mathilde", "Matilde")]
    assert [(p.left, p.right) for p in found.ambiguous] == [("Ann", "ann"), ("Ann", "ANN")]
    assert found.only_left == ["Nobody"]
    assert found.only_right == ["Somebody"]
    assert not found.complete


def test_nothing_is_lost():
    left = ["a", "a", "A", "b ", "c", "1", 2, None, "Mathilde", "Mathilde"]
    right = ["a", "B", "B", "d", 1, "2", "", "Matilde", "e"]
    found = match(left, right)
    pairs = found.equal + found.same_but + found.maybe + found.ambiguous
    assert {repr(p.left) for p in pairs} | set(map(repr, found.only_left)) == set(map(repr, left))
    assert {repr(p.right) for p in pairs} | set(map(repr, found.only_right)) == set(
        map(repr, right)
    )
    assert len(found.maybe) == 2


def test_many_items_for_one_value():
    found = match(["FR", "fr", "fr "], ["FR"])
    assert found.complete
    assert found.translation() == {"FR": "FR", "fr": "FR", "fr ": "FR"}
    other_way = match(["FR"], ["FR", "fr", "fr "])
    assert other_way.complete
    assert len(other_way.same_but) == 2


def test_the_closest_value_wins():
    found = match(["paul"], ["Paul", "Paul "])
    assert found.same_but[0].right == "Paul"


def test_key():
    orders = [{"client": "ACME ", "total": 3}]
    clients = [("acme", "Paris")]
    found = match(orders, clients, key=lambda o: o["client"], right_key=lambda c: c[0])
    assert found.same_but[0].right == ("acme", "Paris")
    assert found.translation() == {"ACME ": "acme"}


def test_a_changed_digit_is_never_a_typing_mistake():
    found = match(["INV-1001"], ["INV-1002"])
    assert not found.maybe


def test_a_typing_mistake_with_two_answers_is_not_kept():
    assert not match(["Marion"], ["Marios", "Mariok"]).maybe


def test_swapped_letters():
    assert match(["Micheal"], ["Michael"]).maybe


def test_skip():
    found = match(["a"], ["A"], skip=["case"])
    assert found.only_left == ["a"]
    with pytest.raises(ValueError, match="unknown rule"):
        match([], [], skip=["nope"])


def test_items_that_need_a_key():
    with pytest.raises(TypeError, match="key="):
        match([{"a": 1}], [])


def test_empty():
    assert match([], []).complete
    assert match(iter("ab"), iter("ab")).complete


def test_report():
    text = str(match([f"n{i} " for i in range(5)] + ["x"], [f"n{i}" for i in range(5)]))
    assert text == (
        "0 equal\n"
        "5 the same, but not equal\n"
        "  edge_spaces: 5\n"
        "    'n0 ' ~ 'n0': the first has a space at the end\n"
        "    'n1 ' ~ 'n1': the first has a space at the end\n"
        "    'n2 ' ~ 'n2': the first has a space at the end\n"
        "    ... and 2 more\n"
        "1 only on the left\n"
        "  'x'\n"
        "0 only on the right"
    )


def test_big_lists():
    left = [f"Customer {i} " for i in range(20_000)]
    right = [f"customer {i}" for i in range(20_000)]
    start = time.perf_counter()
    found = match(left, right)
    assert found.complete
    assert time.perf_counter() - start < 60


def test_many_values_that_look_the_same():
    found = match(["a" + " " * i for i in range(300)], ["a"])
    assert found.complete


def test_find():
    assert find("a", ["a"]).present
    found = find("paul", ["Paul ", "Paul", "Pierre"])
    assert not found.present
    assert [e.second for e in found.same_but] == ["Paul", "Paul "]
    assert "'paul' is not there, but:" in str(found)
    assert find("Mathilde", {"Matilde": 1}).close == ("Matilde",)
    assert "Closest: 'Matilde'" in str(find("Mathilde", {"Matilde": 1}))
    assert "nothing looks like it" in str(find("a", []))
    assert find(1, ["1"]).same_but
    assert str(find("a", ["a"])) == "'a' is there."
