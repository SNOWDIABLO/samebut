"""Two values look the same but are not equal? Get the reason in plain words.

>>> import samebut
>>> print(samebut.explain("Paul ", "paul"))
'Paul ' and 'paul' are the same, but:
- the first has a space at the end
- upper and lower case is different
"""

from ._explain import ALL_RULES as RULES
from ._explain import explain
from ._find import Search, find
from ._match import Matching, Pair, match
from ._report import Explanation, Reason, Status

__version__ = "0.1.1"
__all__ = [
    "RULES",
    "Explanation",
    "Matching",
    "Pair",
    "Reason",
    "Search",
    "Status",
    "explain",
    "find",
    "match",
]
