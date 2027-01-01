import subprocess
"""Tests for handoff.hands.run.

Every test launches a tiny Python program with sys.executable, so no external
binaries are needed.

The three timeout tests depend on Windows `taskkill` (on timeout the whole
process tree is killed). They are skipped when `taskkill` is not on PATH.
"""

import shutil
import sys
import time

import pytest

from handoff.hands import run

PY = sys.executable

needs_taskkill = pytest.mark.skipif(
    shutil.which("taskkill") is None,
    reason="tree-kill on timeout uses Windows taskkill",
)


def test_success():
    r = run(PY, "--version")
    assert r.error is None
    assert r.exit_code == 0
    assert "Python" in r.stdout


def test_nonzero_exit_is_data_not_an_error():
    # A program that ran and failed: real exit code, details in stderr, no `error`.
    r = run(PY, "--banana")
    assert r.error is None
    assert r.exit_code not in (0, None)
    assert "banana" in r.stderr


def test_missing_binary():
    r = run("this_does_not_exist.exe")
    assert r.exit_code is None
    assert r.error is not None
    assert "this_does_not_exist.exe" in r.error
    assert r.stdout == "" and r.stderr == ""


def test_invalid_utf8_is_replaced_not_a_crash():
    # The child writes the raw byte 0xff, which is not valid UTF-8.
    r = run(PY, "-c", r"import sys; sys.stdout.buffer.write(b'ok \xff done')")
    assert r.error is None
    assert r.stdout == "ok \ufffd done"


def test_utf8_text_survives():
    r = run(PY, "-X", "utf8", "-c", "print('héllo ✓')")
    assert r.error is None
    assert r.stdout.strip() == "héllo ✓"


@needs_taskkill
def test_timeout_reports_error_and_no_exit_code():
    r = run(PY, "-c", "import time; time.sleep(10)", timeout=1)
    assert r.exit_code is None
    assert r.error is not None
    assert "timed out" in r.error


def _parent_that_spawns_grandchild(started, marker, grandchild_sleep):
    """Source for a program that starts a grandchild, then sleeps for a minute.

    - the parent writes `started` right after starting the grandchild, so the
      test can check the grandchild really existed before the timeout hit
    - the grandchild writes `marker` if it is still alive after its sleep
    """
    grandchild = (
        f"import time; time.sleep({grandchild_sleep}); "
        f"open({str(marker)!r}, 'w').write('alive')"
    )
    return (
        "import subprocess, sys, time; "
        f"subprocess.Popen([sys.executable, '-c', {grandchild!r}]); "
        f"open({str(started)!r}, 'w').write('1'); "
        "time.sleep(60)"
    )


@needs_taskkill
def test_timeout_does_not_wait_for_grandchild(tmp_path):
    # Bug this guards against: run() returned only after the grandchild
    # finished (8s here), not when the timeout hit. That was the behaviour of
    # subprocess.run on Windows, so this test is a regression guard against
    # switching back to it. (It does not catch a missing tree-kill; the test
    # below does.)
    code = _parent_that_spawns_grandchild(
        tmp_path / "started", tmp_path / "marker", grandchild_sleep=8
    )
    t0 = time.monotonic()
    r = run(PY, "-c", code, timeout=2)
    elapsed = time.monotonic() - t0
    assert r.error is not None and "timed out" in r.error
    assert elapsed < 5, f"run() took {elapsed:.1f}s, it waited for the grandchild"


@needs_taskkill
def test_timeout_kills_grandchild(tmp_path):
    # Bug this guards against: the parent was killed, but the grandchild kept
    # running and finished its work after run() had already returned.
    started, marker = tmp_path / "started", tmp_path / "marker"
    code = _parent_that_spawns_grandchild(started, marker, grandchild_sleep=3)
    run(PY, "-c", code, timeout=2)
    assert started.exists(), "setup too slow: the grandchild never started"
    time.sleep(3)  # the grandchild would have written `marker` by now
    assert not marker.exists(), "grandchild survived the timeout"


def test_a_child_cannot_read_the_users_input():
    code = "from handoff.hands import run; import sys; print(repr(run(sys.executable, '-c', 'print(input())').stdout))"
    done = subprocess.run([sys.executable, "-c", code], input="typed by user\n", capture_output=True, text=True)

    assert done.stdout.strip() == "''"
