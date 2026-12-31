import pytest
from handoff.contract import Result, ToolSpec
from handoff.tools.middleware import execute


def make_tool(ran, risky):
    def run(**args):
        ran.append(args)
        return Result(ok=True, output="done")
    return ToolSpec("t", "test tool", {"type": "object", "properties": {}}, run, risky=risky)


def test_safe_tool_never_asks():
    ran, asked = [], []
    result = execute(make_tool(ran, False), {}, confirm=lambda n, a, note: asked.append(n))
    assert result.ok and ran and not asked


def test_yes_runs_the_tool_and_shows_what_it_will_do():
    ran, asked = [], []
    result = execute(make_tool(ran, True), {"p": 1}, confirm=lambda n, a, note: asked.append((n, a)) or True)
    assert result.ok and ran == [{"p": 1}]
    assert asked == [("t", {"p": 1})]


@pytest.mark.parametrize("confirm", [None, (lambda n, a, note: False), (lambda n, a, note: "no")], ids=["no_asker", "says_no", "not_a_bool"])
def test_anything_but_yes_blocks_the_tool(confirm):
    ran = []
    result = execute(make_tool(ran, True), {}, confirm=confirm)
    assert not result.ok and result.error
    assert ran == []


def test_raising_preview_blocks_the_tool_without_asking():
    ran, asked = [], []

    def preview(args):
        raise ValueError("no preview")

    tool = make_tool(ran, True)
    tool.preview = preview
    result = execute(tool, {}, confirm=lambda n, a, note: asked.append(n) or True)

    assert not result.ok and "no preview" in result.error
    assert asked == []
    assert ran == []


@pytest.mark.parametrize("answer, passed_on", [("use read_file instead", True), (False, False)])
def test_the_users_words_reach_the_model(answer, passed_on):
    ran = []

    result = execute(make_tool(ran, True), {}, confirm=lambda n, a, note: answer)

    assert not result.ok and ran == []
    assert ("User said: use read_file instead" in result.error) is passed_on
    assert ("User said" in result.error) is passed_on
