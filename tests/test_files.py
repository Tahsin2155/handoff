import pytest

from handoff.contract import Result
from handoff.model.base import ToolCall
from handoff.tools.files import make_read_file, make_list_dir
from handoff.tools.registry import ToolRegistry


@pytest.fixture
def read_file(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "notes.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    registry = ToolRegistry()
    registry.register(make_read_file(work))
    return lambda path: registry.call(ToolCall("c1", "read_file", {"path": str(path)}))

@pytest.fixture
def list_dir(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "secret").mkdir()
    (work / "notes.txt").write_text("hello", encoding="utf-8")
    (work / "secret" / "secret.txt").write_text("pass@123", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    registry = ToolRegistry()
    registry.register(make_list_dir(work))
    return lambda path: registry.call(ToolCall("c1", "list_dir", {"path": str(path)}))


def test_reads_a_file(read_file):
    assert read_file("notes.txt") == Result(ok=True, output="hello")


@pytest.mark.parametrize("escape", ["relative", "absolute"])
def test_refuses_a_path_outside_the_work_dir(read_file, tmp_path, escape):
    path = "../secret.txt" if escape == "relative" else tmp_path / "secret.txt"

    result = read_file(path)

    assert not result.ok
    assert "outside the working directory" in result.error
    assert result.output == ""


def test_missing_file_fails(read_file):
    result = read_file("nope.txt")

    assert not result.ok
    assert "FileNotFoundError" in result.error

def test_list_dir(list_dir):
    assert list_dir(".") == Result(ok=True, output="secret/\nnotes.txt")
    assert list_dir("secret") == Result(ok=True, output="secret.txt")

def test_list_dir_outside_work_dir(list_dir, tmp_path):
    result = list_dir("../secret.txt")

    assert not result.ok
    assert "outside the working directory" in result.error
    assert result.output == ""
