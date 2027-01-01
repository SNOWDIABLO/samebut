# Changelog

## 0.1.2 (2027-01-01)

- Fixed: two different whole numbers, such as barcodes, were said to be the same but for rounding
  when one of them was a text or a float.
- Fixed: the minus sign of an amount (`-$5.00`, `- 120`, `120-`) was dropped as punctuation.

## 0.1.1

- Security: a very long text made of punctuation or zeros could take seconds to compare
  (quadratic time). Update if you compare texts sent by strangers.
- Fixed: numbers of more than 4300 digits made `match` and the reports fail.

## 0.1.0 (2026-12-25)

First version: `explain`, `match`, `find` and the `samebut` command.
