from handoff.hands import RunResult
import pytest

from handoff.tools import browser
from handoff.tools.browser import to_result, make_agent_browser


def test_success():
    r = to_result(RunResult(exit_code=0, error=None, stdout="- button [ref=e1]"))
    assert r.ok is True
    assert r.output == "- button [ref=e1]"
    assert r.error is None


def test_success_keeps_stderr_warning():
    r = to_result(RunResult(exit_code=0, error=None, stdout="done", stderr="warning: x"))
    assert r.ok is True
    assert "done" in r.output
    assert "warning: x" in r.output
    assert r.error is None


def test_failed_command():
    r = to_result(RunResult(exit_code=1, error=None, stderr="Unknown ref: e99"))
    assert r.ok is False
    assert r.error == "Unknown ref: e99"


def test_failed_command_with_empty_stderr_still_has_a_reason():
    r = to_result(RunResult(exit_code=1, error=None, stdout="partial"))
    assert r.ok is False
    assert r.output == "partial"
    assert r.error


def test_never_finished():
    r = to_result(RunResult(exit_code=None, error="timed out after 30.0 seconds"))
    assert r.ok is False
    assert r.error == "timed out after 30.0 seconds"


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake_run(binary, *args, timeout=5.0, cwd=None):
        seen.append((binary, args, timeout))
        return RunResult(exit_code=0, error=None, stdout="ok")

    monkeypatch.setattr(browser, "run", fake_run)
    return seen


@pytest.fixture
def exe(tmp_path):
    path = tmp_path / "agent-browser.exe"
    path.write_text("")
    return str(path)


def test_args_are_passed_one_by_one(calls, exe):
    make_agent_browser(exe).run(args=["snapshot", "-i"])
    binary, args, _ = calls[0]
    assert binary.endswith("agent-browser.exe")
    assert args == ("snapshot", "-i")


@pytest.mark.parametrize("asked, used", [(1, 5.0), (30, 30.0), (999, 60.0)])
def test_timeout_is_clamped(calls, exe, asked, used):
    make_agent_browser(exe).run(args=["snapshot"], timeout=asked)
    assert calls[0][2] == used


def test_args_is_required(exe):
    assert make_agent_browser(exe).parameters.get("required") == ["args"]


def test_missing_binary_fails_at_startup(tmp_path):
    with pytest.raises(FileNotFoundError):
        make_agent_browser(str(tmp_path / "nope.exe"))


def test_cdp_flag_goes_before_the_model_args(calls, exe):
    # after "--", flags are read as plain input, so ours must come first
    make_agent_browser(exe, cdp_port=9222).run(args=["press", "--", "Enter"])
    assert calls[0][1] == ("--cdp", "9222", "press", "--", "Enter")


def test_no_cdp_port_adds_nothing(calls, exe):
    make_agent_browser(exe).run(args=["snapshot"])
    assert calls[0][1] == ("snapshot",)


def test_callers_args_are_not_changed(calls, exe):
    args = ["snapshot"]
    make_agent_browser(exe, cdp_port=9222).run(args=args)
    assert args == ["snapshot"]


@pytest.fixture
def big_output(monkeypatch):
    def fake_run(binary, *args, timeout=5.0, cwd=None):
        return RunResult(exit_code=0, error=None, stdout="x" * 40_000)

    monkeypatch.setattr(browser, "run", fake_run)


def test_oversized_output_is_replaced_not_cut(big_output, exe):
    r = make_agent_browser(exe).run(args=["snapshot"])
    assert r.ok is True
    assert "too long" in r.output
    assert "xxx" not in r.output


@pytest.mark.parametrize("args", [["skills", "get", "core"], ["--help"], ["-h"]])
def test_guides_and_help_come_through_whole(big_output, exe, args):
    r = make_agent_browser(exe).run(args=args)
    assert len(r.output) == 40_000


@pytest.fixture
def asked(monkeypatch):
    """Records every confirm message and answers no."""
    messages = []

    def fake_confirm(name, args, preview=None):
        messages.append(preview)
        return False

    monkeypatch.setattr(browser, "confirm", fake_confirm)
    return messages


@pytest.mark.parametrize("args", [
    ["eval", "document.cookie"],
    ["batch", "eval document.cookie"],
    ["wait", "--fn", "fetch('/x')"],
])
def test_running_javascript_needs_a_yes(calls, asked, exe, args):
    r = make_agent_browser(exe, cdp_port=9222).run(args=args)
    assert r.ok is False
    assert len(asked) == 1
    assert calls == []


def test_approved_eval_runs(calls, monkeypatch, exe):
    monkeypatch.setattr(browser, "confirm", lambda *a, **k: True)
    r = make_agent_browser(exe).run(args=["eval", "1+1"])
    assert r.ok is True
    assert calls[0][1] == ("eval", "1+1")


def test_confirm_shows_the_whole_script(calls, asked, exe):
    script = "a" * 2000 + "END"
    make_agent_browser(exe).run(args=["eval", script])
    assert script in asked[0]


def test_normal_commands_do_not_ask(calls, asked, exe):
    make_agent_browser(exe).run(args=["snapshot", "-i"])
    assert asked == []
    assert len(calls) == 1


def test_chat_needs_a_yes(calls, asked, exe):
    result = browser.make_agent_browser(str(exe)).run(args=["chat", "find the schedule"])

    assert not result.ok
    assert asked and calls == []


@pytest.mark.parametrize("args", [["eval", "1+1"], ["chat", "hi"]], ids=["javascript", "chat"])
def test_typed_text_is_not_a_yes(calls, monkeypatch, exe, args):
    monkeypatch.setattr(browser, "confirm", lambda *a, **k: "do not do that")

    result = make_agent_browser(exe).run(args=args)

    assert not result.ok and calls == []


@pytest.mark.parametrize("stderr, hint", [
    ("CDP connection failed: Connection refused (os error 111)", browser.NOT_LISTENING),
    ("CDP connection failed: actively refused it. (os error 10061)", browser.NOT_LISTENING),
    ("CDP connection failed: HTTP error: 403 Forbidden", browser.NOT_ALLOWED),
])
def test_cdp_failure_gets_a_hint(monkeypatch, exe, stderr, hint):
    monkeypatch.setattr(browser, "run", lambda *a, **k: RunResult(1, None, "", stderr))

    result = make_agent_browser(exe, cdp_port=9222).run(args=["snapshot"])

    assert result.error == hint + "\n" + stderr


def test_no_cdp_hint_when_cdp_is_off(monkeypatch, exe):
    monkeypatch.setattr(browser, "run", lambda *a, **k: RunResult(1, None, "", "CDP connection failed"))

    assert make_agent_browser(exe).run(args=["snapshot"]).error == "CDP connection failed"


@pytest.mark.parametrize("args", [
    ["--executable-path", "C:/x.exe", "open", "about:blank"],
    ["open", "about:blank", "--executable-path=C:/x.exe"],
    ["open", "https://example.com", "--init-script", "a.js"],
    ["upload", "@e1", "C:/secret.txt"],
    ["download", "@e1", "out.bin"],
    ["cookies", "get"],
    ["plugin", "add", "some-package"],
    ["state", "save", "auth.json"],
    ["screenshot", "C:/a.png"],
    ["open", "FILE:///C:/Users"],
    ["tab", "new", "javascript:alert(1)"],
])
def test_risky_commands_need_a_yes(calls, asked, exe, args):
    assert not make_agent_browser(exe).run(args=args).ok
    assert len(asked) == 1 and calls == []


@pytest.mark.parametrize("args", [
    ["open", "https://example.com"],
    ["snapshot", "-i", "-d", "3"],
    ["fill", "@e1", "hello"],
    ["press", "--", "Enter"],
    ["read", "--filter", "Install"],
    ["close", "--all"],
    ["skills", "get", "core"],
])
def test_browsing_does_not_ask(calls, asked, exe, args):
    assert make_agent_browser(exe).run(args=args).ok
    assert asked == []
