import pytest

from handoff.contract import Result
from handoff.model.base import ToolCall
from handoff.tools.files import make_read_file, make_tree_dir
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
def tree(tmp_path):
    work = tmp_path / "work"
    (work / "src" / "pkg").mkdir(parents=True)
    (work / "src" / "pkg" / "main.py").write_text("", encoding="utf-8")
    (work / "notes.txt").write_text("", encoding="utf-8")
    (work / ".env").write_text("", encoding="utf-8")
    (work / "node_modules").mkdir()
    registry = ToolRegistry()
    registry.register(make_tree_dir(work))
    return lambda **args: registry.call(ToolCall("c1", "tree_dir", args))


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

def test_tree_shows_one_level_by_default(tree):
    assert tree() == Result(ok=True, output="├── src/\n└── notes.txt")


def test_tree_goes_deeper_with_depth(tree):
    assert tree(depth=2) == Result(ok=True, output="├── src/\n│   └── pkg/\n└── notes.txt")


def test_tree_clamps_depth_to_5(tree, tmp_path):
    (tmp_path / "work" / "a" / "b" / "c" / "d" / "e" / "f").mkdir(parents=True)

    output = tree(depth=50).output

    assert "e/" in output
    assert "f/" not in output


def test_tree_of_an_empty_folder(tree, tmp_path):
    (tmp_path / "work" / "empty").mkdir()

    assert tree(path="empty") == Result(ok=True, output="(empty directory)")


def test_tree_refuses_a_path_outside_the_work_dir(tree):
    result = tree(path="..")

    assert not result.ok
    assert "outside the working directory" in result.error
