import pytest
from handoff.ui.dialogs import confirm


@pytest.mark.parametrize("answer, expected", [("y", True), ("YES", True), (" y ", True), ("", False), ("n", False), ("yep", False)])
def test_only_a_clear_yes_approves(monkeypatch, answer, expected):
    monkeypatch.setattr("builtins.input", lambda prompt="": answer)

    assert confirm("write_file", {"path": "a.txt"}) is expected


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
