# samebut

Two values look the same, but Python says they are not equal. `samebut` tells you why, in plain words.

```python
>>> import samebut
>>> "Zoé\xa0" == "zoé"
False
>>> print(samebut.explain("Zoé\xa0", "zoé"))
'Zoé\xa0' and 'zoé' are the same, but:
- the first has a NO-BREAK SPACE at the end
- upper and lower case is different

```

It also does it for two whole lists: customers from two files, keys before a `merge`, names typed by hand.

No dependency. Python 3.11 or later.

## Install

Not on PyPI yet. From a copy of this folder:

```
pip install .
```

## Two values: `explain`

```python
>>> print(samebut.explain("12", 12))
'12' and 12 are the same, but:
- the first is text, the second is a number
>>> print(samebut.explain("1 234,50 €", "1234.5"))
'1 234,50 €' and '1234.5' are the same, but:
- the same number, 1234.50, is written in two ways
>>> print(samebut.explain({"name": "Paul "}, {"name": "Paul"}))
{'name': 'Paul '} and {'name': 'Paul'} are the same, but:
- at ['name']: the first has a space at the end
>>> print(samebut.explain("INV-1001", "INV-1002"))
'INV-1001' and 'INV-1002' are different:
- first difference at character 8: '1' vs '2'

```

In code, use `.status` (`EQUAL`, `SAME_BUT` or `DIFFERENT`), `.rules` and `.reasons`:

```python
>>> found = samebut.explain("Paul ", "paul")
>>> found.status is samebut.Status.SAME_BUT
True
>>> found.rules
('edge_spaces', 'case')

```

## Two lists: `match`

```python
>>> found = samebut.match(
...     ["Paul", "zoé ", "Dupont, Jean", "Mathilde", "Nobody"],
...     ["Paul", "Zoé", "Jean Dupont", "Matilde"],
... )
>>> print(found)
1 equal
2 the same, but not equal
  edge_spaces + case: 1
    'zoé ' ~ 'Zoé': the first has a space at the end; upper and lower case is different
  punctuation + word_order: 1
    'Dupont, Jean' ~ 'Jean Dupont': punctuation is different; word order is different
1 one letter apart, to be checked
  'Mathilde' ~ 'Matilde': first difference at character 4: 'h' vs 'i'
1 only on the left
  'Nobody'
0 only on the right

```

`found.translation()` gives the sure pairs as a dictionary, to repair one side:

```python
>>> found.translation()
{'Paul': 'Paul', 'zoé ': 'Zoé', 'Dupont, Jean': 'Jean Dupont'}

```

With pandas, before a merge:

```python
table = samebut.match(orders["client"], clients["name"]).translation()
orders["client"] = orders["client"].map(table).fillna(orders["client"])
```

For lists of dictionaries or objects, say what to compare with `key=` (and `right_key=` if it is not the same on the right).

When several values fit equally well, `match` does not choose: they are in `.ambiguous`. Two values that differ by a digit are never called a typing mistake.

## One value that is "not there": `find`

```python
>>> stock = {"Blue shirt": 3, "Red shirt": 1}
>>> print(samebut.find("blue  shirt", stock))
'blue  shirt' is not there, but:
'blue  shirt' and 'Blue shirt' are the same, but:
- repeated spaces are different
- upper and lower case is different

```

## In a terminal

```
samebut "Paul " "paul"
samebut customers.csv orders.csv --on name --on-right client
samebut list1.txt list2.txt --all
```

It reads CSV files with commas, semicolons or tabs, in UTF-8, UTF-16 or Windows-1252. The exit code is 0 if everything is equal, 1 if not, 2 if it could not run.

## Rules

A reason always has the name of a rule. `skip` turns a rule off: what it covers is then a real difference. For example `skip=["case"]` for passwords or codes.

| Rule | What it covers |
| --- | --- |
| `encoding` | `CafÃ©` and `Café` |
| `line_endings` | Windows and Unix line endings |
| `unicode_form` | the same accent stored in two ways (NFC and NFD) |
| `hidden` | zero width space, byte order mark and others |
| `space_kind` | no-break space, tab |
| `edge_spaces`, `repeated_spaces` | spaces around, double spaces |
| `quotes`, `dashes` | `’` and `'`, `–` and `-` |
| `compatibility` | ligatures (`ﬁ`), wide letters |
| `lookalike` | a Cyrillic or Greek letter that looks like a Latin one |
| `case`, `accents` | `Zoé` and `zoe` |
| `digit_groups` | `06 12 34 56 78` and `0612345678` |
| `leading_zeros` | `01234` and `1234` |
| `punctuation`, `word_order`, `spacing` | `Dupont, Jean` and `Jean Dupont`, `Snow Diablo` and `SnowDiablo` |
| `missing` | `None`, NaN, empty text, `N/A` |
| `type` | `"12"` and `12`, a tuple and a list, an enum and its value |
| `number_format`, `rounding` | `1 234,50` and `1234.5`, `0.1 + 0.2` and `0.3` |
| `date_format`, `date_time` | `25/12/2026` and `2026-12-25`, a date and the same day at midnight |
| `order` | the same items in another order |

## Limits

- "The same, but" is a help for a person, not a proof. `01234` and `1234` can be two real codes: read the reasons, and use `skip`.
- `1,234` can be 1234 or 1.234, and `03/04/2026` can be in March or April. The reason says how it was read. When both dates are unclear, both are read with the day first.
- Dates are only read when they are written with digits. `25 December 2026` is not understood.
- The lookalike table covers common Cyrillic and Greek letters only. It is not a security tool.
- In a list inside a value, items are compared one by one. There is no search for an inserted item.
- Tested on Windows only so far, with Python 3.11 to 3.14.

## Other tools

Parts of this exist elsewhere, and may suit you better:

- [joinwhy](https://pypi.org/project/joinwhy/) explains pandas joins on text columns, with duplicate keys and row counts. [joinspy](https://cran.r-project.org/web/packages/joinspy/vignettes/why-keys-dont-match.html) does this in R.
- [Charaudit](https://github.com/cloudydreamland/Charaudit) looks for hidden and lookalike characters in much more depth.
- [ftfy](https://pypi.org/project/ftfy/) repairs broken encodings, far beyond the one case covered here.
- [DeepDiff](https://pypi.org/project/deepdiff/) lists the differences between two nested objects.
- [RapidFuzz](https://pypi.org/project/RapidFuzz/) gives a similarity score, when values are truly different texts.

`samebut` puts the everyday causes in one small package, for any values, and answers with a reason instead of a score.

## License

MIT
