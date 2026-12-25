"""What the functions return."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    EQUAL = "equal"
    SAME_BUT = "same_but"
    DIFFERENT = "different"


@dataclass(frozen=True)
class Reason:
    """One thing that keeps two values from being equal."""

    rule: str
    """Short stable name, such as ``"case"``. It can be given to ``skip``."""
    message: str
    path: str = ""
    """Where it is inside a list, a dictionary or an object, such as ``['name'][2]``."""

    def __str__(self) -> str:
        return f"at {self.path}: {self.message}" if self.path else self.message


@dataclass(frozen=True)
class Explanation:
    """The answer of :func:`samebut.explain`."""

    first: object
    second: object
    status: Status
    reasons: tuple[Reason, ...] = ()

    @property
    def rules(self) -> tuple[str, ...]:
        """The name of each reason, once."""
        return tuple(dict.fromkeys(reason.rule for reason in self.reasons))

    def __str__(self) -> str:
        pair = f"{short(self.first)} and {short(self.second)}"
        if self.status is Status.EQUAL:
            return f"{pair} are equal."
        if self.status is Status.SAME_BUT:
            return f"{pair} are the same, but:" + bullets(self.reasons)
        return f"{pair} are different:" + bullets(self.reasons)


def bullets(reasons: tuple[Reason, ...]) -> str:
    return "".join(f"\n- {reason}" for reason in reasons)


def short(value: object, limit: int = 60) -> str:
    try:
        text = repr(value)
    except ValueError:  # Python refuses to write numbers of more than 4300 digits
        text = f"<{type(value).__name__} too long to show>"
    return text if len(text) <= limit else text[: limit - 3] + "..."
