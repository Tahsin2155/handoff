import re

import pytest

from handoff.hands import RunResult
from handoff.helper_func import truncate
from handoff.tools.shell import runresult_to_result


def numbered(length):
    """Text where every part is different, so a wrong slice shows up."""
    return "".join(f"{i:07d}," for i in range(length // 8 + 1))[:length]


def cut_count(output):
    return int(re.search(r"\((\d+) characters cut", output).group(1))


@pytest.mark.parametrize("length", [0, 1, 7999, 8000])
def test_text_that_fits_is_unchanged(length):
    text = numbered(length)

    assert truncate(text) == text


@pytest.mark.parametrize("length", [8001, 100_000])
def test_long_text_keeps_head_and_tail_and_counts_the_cut(length):
    text = numbered(length)

    output = truncate(text)

    assert output.startswith(text[:5600])
    assert output.endswith(text[-2400:])
    assert cut_count(output) == length - 8000


def test_a_custom_limit_is_used():
    text = numbered(500)

    output = truncate(text, limit=100)

    assert output.startswith(text[:70])
    assert output.endswith(text[-30:])
    assert cut_count(output) == 400


def test_shell_truncates_stdout_and_stderr_separately():
    stdout = "OUT-START " + "o" * 20_000 + " OUT-END"
    stderr = "ERR-START " + "e" * 20_000 + " ERR-END"

    output = runresult_to_result(RunResult(3, None, stdout, stderr)).output

    assert output.startswith("exit code: 3")
    for marker in ("OUT-START", "OUT-END", "ERR-START", "ERR-END"):
        assert marker in output
    assert output.count("characters cut") == 2
    assert len(output) < 17_000


def test_shell_leaves_short_output_alone():
    output = runresult_to_result(RunResult(0, None, "hello", "oops")).output

    assert "hello" in output and "oops" in output
    assert "characters cut" not in output
