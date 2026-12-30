import pytest

from handoff.contract import Result
from handoff.ui import console as ui


def test_brackets_in_untrusted_text_are_kept(capsys):
    ui.show_tool_call("read_file", {"path": "[a].txt"}, Result(ok=True, output="keep [this] text"))
    ui.show_confirm("write_file", {}, "overwrite [bold]x[/bold]")
    ui.show_error("bad [/] tag")

    shown = capsys.readouterr().out
    for text in ("[a].txt", "keep [this] text", "[bold]x[/bold]", "bad [/] tag"):
        assert text in shown


def test_failed_tool_shows_status_and_error(capsys):
    ui.show_tool_call("powershell", {}, Result(ok=False, error="boom"))

    shown = capsys.readouterr().out
    assert "FAILED" in shown and "boom" in shown


def test_thinking_lets_errors_through():
    with pytest.raises(TimeoutError):
        with ui.thinking():
            raise TimeoutError
