import pytest
from handoff.tools import memory
from handoff.model.base import ToolCall
from handoff.tools.registry import ToolRegistry
from handoff.tools.memory import make_read_memory_tool, make_write_memory_tool, make_update_memory_tool
from handoff.tools.memory import build_index, read_memory, write_memory, update_memory


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def doc(description):
    return f"---\ndescription: {description}\n---\nbody\n"


def test_nested_files_sorted(tmp_path):
    write(tmp_path, "people/sam.md", doc("Sam"))
    write(tmp_path, "areas/handoff.md", doc("Handoff: status"))
    assert build_index(str(tmp_path)) == (
        "areas/handoff.md: Handoff: status\npeople/sam.md: Sam"
    )


def test_missing_or_empty_description_lists_path_only(tmp_path):
    write(tmp_path, "a.md", "description: body text, not frontmatter\n")
    write(tmp_path, "b.md", "---\ndescription:\n---\n")
    assert build_index(str(tmp_path)) == "a.md\nb.md"


def test_always_loaded_files_skipped(tmp_path):
    write(tmp_path, "profile.md", doc("me"))
    write(tmp_path, "preferences.md", doc("prefs"))
    assert build_index(str(tmp_path)) == ""

@pytest.mark.parametrize("bad", ["../secret.md", "areas/../../secret.md"])
def test_read_stays_inside_root(tmp_path, bad):
    root = tmp_path / "memory"
    (root / "areas").mkdir(parents=True)
    (tmp_path / "secret.md").write_text("secret")
    with pytest.raises(FileNotFoundError):
        read_memory(str(root), bad)

def test_stale_write_is_rejected(tmp_path):
    root = str(tmp_path)
    write_memory(root, "a.md", "one", None)
    _, version = read_memory(root, "a.md")
    write_memory(root, "a.md", "two", version)      # someone else edits

    with pytest.raises(ValueError):
        write_memory(root, "a.md", "three", version)
    assert read_memory(root, "a.md")[0] == "two"

def test_none_cannot_overwrite(tmp_path):
    root = str(tmp_path)
    write_memory(root, "a.md", "one", None)
    with pytest.raises(ValueError):
        write_memory(root, "a.md", "two", None)

def test_write_returns_new_version(tmp_path):
    root = str(tmp_path)
    version = write_memory(root, "a.md", "one", None)
    assert version == read_memory(root, "a.md")[1]

def test_update_memory(tmp_path):
    root = str(tmp_path)
    version = write_memory(root, "a.md", "tea tea coffee", None)

    with pytest.raises(ValueError):
        update_memory(root, "a.md", "tea", "milk", version)   # appears twice

    update_memory(root, "a.md", "coffee", "milk", version)
    assert read_memory(root, "a.md")[0] == "tea tea milk"


def call(root, name, **args):
    registry = ToolRegistry(confirm=lambda *_: True)
    for make in (make_read_memory_tool, make_write_memory_tool, make_update_memory_tool):
        registry.register(make(root))
    return registry.call(ToolCall(call_id="1", name=name, args=args))


def test_tools_write_edit_and_read(tmp_path):
    root = str(tmp_path)
    created = call(root, "write_memory", rel_path="a.md", content="tea")
    assert created.ok, created.error

    version = read_memory(root, "a.md")[1]
    edited = call(root, "update_memory", rel_path="a.md", old="tea",
                  new="milk", expected_version=version)
    assert edited.ok, edited.error

    shown = call(root, "read_memory", rel_path="a.md")
    assert "milk" in shown.output and "version: " in shown.output


def test_tool_errors_become_failed_results(tmp_path):
    result = call(str(tmp_path), "read_memory", rel_path="missing.md")
    assert not result.ok and "missing.md" in result.error


@pytest.mark.parametrize("start", ["- one", "- one\n"])
def test_append_adds_on_a_new_line(tmp_path, start):
    root = str(tmp_path)
    old = write_memory(root, "a.md", start, None)
    new = memory.append_memory(root, "a.md", "- two")
    assert read_memory(root, "a.md") == ("- one\n- two\n", new)
    assert new != old


def test_append_needs_an_existing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        memory.append_memory(str(tmp_path), "new.md", "x")
    assert not (tmp_path / "new.md").exists()


def test_append_tool(tmp_path):
    root = str(tmp_path)
    write_memory(root, "a.md", "one\n", None)
    spec = memory.make_append_memory_tool(root)
    assert spec.name == "append_memory"
    assert spec.run(rel_path="a.md", text="two").ok
    assert read_memory(root, "a.md")[0] == "one\ntwo\n"
