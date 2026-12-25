# Changelog

## 0.1.1

- Security: a very long text made of punctuation or zeros could take seconds to compare
  (quadratic time). Update if you compare texts sent by strangers.
- Fixed: numbers of more than 4300 digits made `match` and the reports fail.

## 0.1.0 (2026-12-25)

First version: `explain`, `match`, `find` and the `samebut` command.
