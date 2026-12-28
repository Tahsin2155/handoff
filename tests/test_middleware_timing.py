import logging

import pytest

from handoff.contract import Result, ToolSpec
from handoff.tools import middleware


class Clock:
    """A fake perf_counter that only moves when a test moves it."""

    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = Clock()
    monkeypatch.setattr(middleware, "perf_counter", fake)
    return fake


@pytest.fixture(autouse=True)
def capture_info(caplog):
    caplog.set_level(logging.INFO, logger=middleware.__name__)


def make_spec(run, risky=False):
    return ToolSpec(
        name="timed",
        description="d",
        parameters={"type": "object", "properties": {}},
        run=run,
        risky=risky,
    )


def logged(caplog):
    [record] = [r for r in caplog.records if r.name == middleware.__name__]
    return record.levelno, record.getMessage()


def returns_ok():
    return Result(ok=True)


def returns_failure():
    return Result(ok=False, error="timed out")


def raises():
    raise RuntimeError("boom")


@pytest.mark.parametrize(
    "run, level, word",
    [
        (returns_ok, logging.INFO, "SUCCESS"),
        (returns_failure, logging.WARNING, "FAILURE"),
        (raises, logging.WARNING, "FAILURE"),
    ],
)
def test_each_run_outcome_is_logged_with_its_time(clock, caplog, run, level, word):
    def timed_run():
        clock.now += 2.5
        return run()

    middleware.execute(make_spec(timed_run), {})

    got_level, message = logged(caplog)
    assert got_level == level
    assert word in message and "timed" in message and "2.5000s" in message


def test_waiting_at_the_confirm_prompt_is_not_counted(clock, caplog):
    def run():
        clock.now += 1.0
        return Result(ok=True)

    def confirm(*_):
        clock.now += 60.0
        return True

    middleware.execute(make_spec(run, risky=True), {}, confirm)

    assert "1.0000s" in logged(caplog)[1]


def test_a_blocked_tool_is_logged_without_a_time(caplog):
    middleware.execute(make_spec(returns_ok, risky=True), {}, lambda *_: False)

    level, message = logged(caplog)
    assert level == logging.INFO
    assert "BLOCKED" in message and not message.endswith("s")


def test_a_failure_is_one_short_line_with_its_arguments(caplog):
    def run(path, content):
        return Result(ok=False, error="first line\nsecond line\n" + "x" * 2000)

    middleware.execute(make_spec(run), {"path": "a.txt", "content": "y\n" * 2000})

    message = logged(caplog)[1]
    assert "\n" not in message
    assert "a.txt" in message and "first line second line" in message
    assert len(message) < 800
