import doctest
from pathlib import Path

import samebut


def test_examples_of_the_readme():
    readme = Path(__file__).parent.parent / "README.md"
    result = doctest.testfile(str(readme), module_relative=False, encoding="utf-8")
    assert result.attempted > 10
    assert result.failed == 0


def test_example_of_the_module():
    assert doctest.testmod(samebut).failed == 0


def test_the_readme_names_every_rule():
    readme = (Path(__file__).parent.parent / "README.md").read_text("utf-8")
    assert [rule for rule in samebut.RULES if f"`{rule}`" not in readme] == []
