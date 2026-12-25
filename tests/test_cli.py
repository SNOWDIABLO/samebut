import subprocess
import sys

import pytest

from samebut._cli import main


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_two_texts(capsys):
    assert main(["a", "A"]) == 1
    assert "case" in capsys.readouterr().out
    assert main(["a", "a"]) == 0
    assert main(["a", "A", "--skip", "case"]) == 1
    assert "different" in capsys.readouterr().out


def test_csv(folder, capsys):
    (folder / "a.csv").write_bytes("id;nom\r\n1;Zoé\r\n2;Paul \r\n".encode("cp1252"))
    (folder / "b.csv").write_bytes("\ufeffname,city\nZoé,Lyon\npaul,Nice\n".encode())
    assert main(["a.csv", "b.csv", "--on", "nom", "--on-right", "name"]) == 1
    out = capsys.readouterr().out
    assert "1 equal" in out
    assert "edge_spaces + case: 1" in out
    assert main(["a.csv", "a.csv", "--on", "nom"]) == 0


def test_text_files(folder, capsys):
    (folder / "a.txt").write_bytes("x\r\ny \r\n\r\n".encode("utf-16"))
    (folder / "b.txt").write_bytes(b"x\ny\n")
    assert main(["a.txt", "b.txt", "--all"]) == 1
    assert "'y ' ~ 'y'" in capsys.readouterr().out


def test_mistakes(folder, capsys):
    (folder / "a.csv").write_text("x,y\n1,2\n")
    (folder / "empty.csv").write_text("")
    (folder / "a.txt").write_text("x")
    for arguments, message in [
        (["a.csv", "a.csv"], "choose a column of a.csv with --on: x, y"),
        (["a.csv", "a.csv", "--on", "z"], "no column 'z' in a.csv: x, y"),
        (["a.csv", "missing.csv"], "file not found: missing.csv"),
        (["empty.csv", "a.csv"], "empty.csv is empty"),
        (["a.txt", "a.txt", "--on", "x"], "has no columns"),
        (["a", "b", "--skip", "nope"], "unknown rule 'nope'"),
    ]:
        assert main(arguments) == 2
        assert message in capsys.readouterr().err


def test_module():
    done = subprocess.run([sys.executable, "-m", "samebut", "é", "e"], capture_output=True)
    assert done.returncode == 1
    assert b"accents are different" in done.stdout
