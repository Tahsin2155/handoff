import json

import pytest

from handoff.contract import Result
from handoff.hands import RunResult
from handoff.model.base import ToolResponse, TurnInput
from handoff.model.gemini_client import build_input
from handoff.tools import screenshot


def capture(monkeypatch, run_result):
    monkeypatch.setattr(screenshot, "run", lambda *a, **k: run_result)
    return screenshot.make_screenshot_tool().run()


def sent(result):
    turn = TurnInput(tool_responses=[ToolResponse(name="screenshot", call_id="c1", result=result)])
    return build_input(turn)[0]


def test_success_is_sent_as_an_image(monkeypatch):
    stdout = json.dumps({"ok": True, "data": {"data": "QUJD"}})
    item = sent(capture(monkeypatch, RunResult(exit_code=0, error=None, stdout=stdout)))
    assert item["result"] == [{"type": "image", "mime_type": "image/png", "data": "QUJD"}]


def test_failure_is_sent_as_text_with_the_reason():
    item = sent(Result(ok=False, error="blocked by user"))
    assert item["result"][0]["type"] == "text"
    assert "blocked by user" in item["result"][0]["text"]


def test_timeout_reason_is_kept(monkeypatch):
    r = capture(monkeypatch, RunResult(exit_code=None, error="timed out"))
    assert r.ok is False
    assert r.error == "timed out"


@pytest.mark.parametrize("stdout", ["Usage: screenshot [OPTIONS]", json.dumps({"ok": True, "data": {"path": "x.png"}})])
def test_success_without_an_image_is_not_a_crash_or_an_image(monkeypatch, stdout):
    r = capture(monkeypatch, RunResult(exit_code=0, error=None, stdout=stdout))
    assert sent(r)["result"][0]["type"] == "text"
