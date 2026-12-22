import pytest

from handoff.contract import Result
from handoff.model.base import ToolCall
from handoff.tools.files import make_read_file
from handoff.tools.registry import ToolRegistry


@pytest.fixture
def read(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "notes.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    registry = ToolRegistry()
    registry.register(make_read_file(work))
    return lambda path: registry.call(ToolCall("c1", "read_file", {"path": str(path)}))


def test_reads_a_file(read):
    assert read("notes.txt") == Result(ok=True, output="hello")


@pytest.mark.parametrize("escape", ["relative", "absolute"])
def test_refuses_a_path_outside_the_work_dir(read, tmp_path, escape):
    path = "../secret.txt" if escape == "relative" else tmp_path / "secret.txt"

    result = read(path)

    assert not result.ok
    assert "outside the working directory" in result.error
    assert result.output == ""


def test_missing_file_fails(read):
    result = read("nope.txt")

    assert not result.ok
    assert "FileNotFoundError" in result.error
