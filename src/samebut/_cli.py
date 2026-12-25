"""The ``samebut`` command."""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from ._explain import explain
from ._match import match
from ._report import Status


def main(arguments: Sequence[str] | None = None) -> int:
    """Return 0 when everything matches, 1 when something does not, 2 when it cannot run."""
    parser = argparse.ArgumentParser(
        prog="samebut",
        description="Say why two texts, or the values of two CSV or text files, are not equal.",
    )
    parser.add_argument("left", help="a .csv, .tsv or .txt file, or a text")
    parser.add_argument("right", help="a file of the same kind, or a text")
    parser.add_argument("--on", metavar="COLUMN", help="column to compare")
    parser.add_argument("--on-right", metavar="COLUMN", help="its name in the right file")
    parser.add_argument(
        "--skip", action="append", default=[], metavar="RULE", help="see the README"
    )
    parser.add_argument("--all", action="store_true", help="show every line, not only examples")
    options = parser.parse_args(arguments)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        files = [_is_file(options.left), _is_file(options.right)]
        if files[0] != files[1]:
            raise ValueError(f"file not found: {options.right if files[0] else options.left}")
        if not files[0]:
            explanation = explain(options.left, options.right, skip=options.skip)
            print(explanation)
            return int(explanation.status is not Status.EQUAL)
        left = read_column(Path(options.left), options.on)
        right = read_column(Path(options.right), options.on_right or options.on)
        result = match(left, right, skip=options.skip)
    except (OSError, ValueError, csv.Error) as error:
        print(f"samebut: {error}", file=sys.stderr)
        return 2
    print(result.to_text(max(len(left) + len(right), 1) ** 2 if options.all else 3))
    return int(bool(result.same_but) or not result.complete)


def _is_file(name: str) -> bool:
    try:
        return Path(name).is_file()
    except (OSError, ValueError):
        return False


def read_column(path: Path, column: str | None) -> list[str]:
    data = path.read_bytes()
    encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        text = data.decode("cp1252", "replace")  # what Excel writes on Windows
    if path.suffix.lower() not in (".csv", ".tsv"):
        if column:
            raise ValueError(f"{path.name} is not a .csv or .tsv file, it has no columns")
        return [line for line in re.split(r"\r\n|\r|\n", text) if line.strip()]
    header = text.split("\n", 1)[0]
    separator = max(",;\t|", key=header.count)
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=separator))
    if not rows:
        raise ValueError(f"{path.name} is empty")
    names = rows[0]
    if column is None:
        if len(names) > 1:
            raise ValueError(f"choose a column of {path.name} with --on: {', '.join(names)}")
        place = 0
    elif column in names:
        place = names.index(column)
    else:
        raise ValueError(f"no column {column!r} in {path.name}: {', '.join(names)}")
    return [row[place] if place < len(row) else "" for row in rows[1:] if row]
