import sys
from types import SimpleNamespace

import pytest
from handoff.ui.dialogs import confirm


@pytest.mark.parametrize("answer, expected", [("y", True), ("YES", True), (" y ", True), ("n", False), ("NO", False),
    ("yep", "yep"), ("Use read_file Instead", "Use read_file Instead")])
def test_answers_are_yes_no_or_the_users_words(monkeypatch, answer, expected):
    monkeypatch.setattr("builtins.input", lambda prompt="": answer)

    answered = confirm("write_file", {"path": "a.txt"})

    assert type(answered) is type(expected) and answered == expected


def test_shows_the_tool_and_args_before_asking(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda prompt="": print(prompt) or "n")

    confirm("write_file", {"path": "a.txt"})

    shown = capsys.readouterr().out
    assert "write_file" in shown and "a.txt" in shown

def test_long_values_are_shortened(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda prompt="": "n")
    content = "START" + "x" * 10_000 + "END"

    confirm("write_file", {"path": "a.txt", "content": content})

    shown = capsys.readouterr().out
    assert "START" in shown and "END" in shown
    assert str(len(content)) in shown
    assert len(shown) < 1000


def test_bare_enter_asks_again(monkeypatch):
    answers = iter(["", "  ", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))

    assert confirm("write_file", {}) is True
    assert next(answers, None) is None


def test_keys_typed_before_the_prompt_are_dropped(monkeypatch):
    buffered = ["y", "\r"]
    fake = SimpleNamespace(kbhit=lambda: bool(buffered), getwch=lambda: buffered.pop(0))
    monkeypatch.setitem(sys.modules, "msvcrt", fake)
    monkeypatch.setattr("builtins.input", lambda prompt="": "n" if not buffered else "y")

    assert confirm("write_file", {}) is False
