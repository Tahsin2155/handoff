import sys
from pathlib import Path

import pytest

from handoff.hands import RunResult, run
from handoff.tools import shell
from handoff.tools.middleware import execute


@pytest.fixture
def calls(monkeypatch):
    recorded = []

    def fake_run(binary, *args, timeout, cwd=None):
        recorded.append((binary, args, timeout, cwd))
        return RunResult(0, None)

    monkeypatch.setattr(shell, "run", fake_run)
    return recorded


@pytest.mark.parametrize("code", [0, 3])
def test_a_command_that_ran_is_ok_and_reports_its_exit_code(code):
    result = shell.runresult_to_result(RunResult(code, None, "out", "err"))

    assert result.ok and result.error is None
    assert f"exit code: {code}" in result.output
    assert "out" in result.output and "err" in result.output


def test_a_command_that_never_finished_is_not_ok():
    result = shell.runresult_to_result(RunResult(None, "timed out"))

    assert not result.ok
    assert result.error == "timed out"


@pytest.mark.parametrize("asked, used", [(1, 5.0), (30, 30.0), (999, 60.0), ("10", 10.0)])
def test_timeout_is_clamped(calls, asked, used):
    shell.make_run_command("powershell").run("dir", asked)

    assert calls[0][2] == used


def test_default_timeout_is_30_seconds(calls):
    shell.make_run_command("powershell").run("dir")

    assert calls[0][2] == 30.0


def test_a_comment_cannot_swallow_the_exit_code_suffix(calls):
    shell.make_run_command("powershell").run("echo hi # note")

    # PowerShell joins everything after -c with spaces
    binary, args = calls[0][:2]
    lines = " ".join(args[args.index("-c") + 1:]).split("\n")

    assert binary == "powershell"
    assert any("echo hi # note" in line for line in lines)
    assert any(line.strip().startswith("if (-not $?)") for line in lines)


def test_preview_shows_the_whole_command_and_effective_timeout(calls):
    command = "echo start\n" + "echo filler\n" * 100 + "Remove-Item important.txt"
    shown = []

    def refuse(name, args, message):
        shown.append(message)
        return False

    tool = shell.make_run_command("powershell")
    result = execute(tool, {"command": command, "timeout": 999}, confirm=refuse)

    assert command in shown[0]
    assert "60.0 seconds" in shown[0]
    assert not result.ok
    assert calls == []


def test_command_starts_in_the_work_dir(calls, tmp_path):
    shell.make_run_command("powershell", work_dir=str(tmp_path)).run("dir")

    assert Path(calls[0][3]) == tmp_path.resolve()


def test_run_starts_the_process_in_cwd(tmp_path):
    result = run(sys.executable, "-c", "import os; print(os.getcwd())", cwd=str(tmp_path))

    assert Path(result.stdout.strip()).resolve() == tmp_path.resolve()


def test_unsupported_shell_is_rejected():
    with pytest.raises(ValueError):
        shell.make_run_command("cmd")


def test_preview_and_description_name_the_starting_folder(tmp_path):
    tool = shell.make_run_command("powershell", work_dir=str(tmp_path))
    folder = str(tmp_path.resolve())

    assert folder in tool.preview({"command": "dir"})
    assert folder in tool.description
