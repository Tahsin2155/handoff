import pytest
from handoff.contract import Result, ToolSpec
from handoff.model.base import ToolCall
from handoff.tools.registry import ToolRegistry
from conftest import make_echo

def test_tool_call(registry):
    result = registry.call(ToolCall("c1", "echo", {"text": "Hello, World!"}))
    assert result.ok
    assert result.output == "Hello, World!"

def test_register_duplicate(registry):
    with pytest.raises(ValueError):
        registry.register(make_echo())

def test_get_not_registered(registry):
    result = registry.get("nope")
    assert result is None

def test_call_not_registered(registry):
    result = registry.call(ToolCall("c1", "nope", {}))
    assert not result.ok
    assert "echo" in result.error

def test_call_with_missing_args(registry):
    result = registry.call(ToolCall("c1", "echo", {}))
    assert not result.ok
    assert "TypeError" in result.error

def test_runtime_error_in_tool(registry):
    def faulty_run(error):
        raise RuntimeError(error)
    
    faulty_tool = ToolSpec(
        name="faulty",
        description="a tool that fails, and returns a Result with an error message",
        parameters={"type": "object", "properties": {"error": {"type": "string"}}},
        run=faulty_run,
    )
    
    registry.register(faulty_tool)
    
    result = registry.call(ToolCall("c1", "faulty", {"error": "trigger"}))
    assert not result.ok
    assert "RuntimeError" in result.error
    assert "trigger" in result.error


def make_other() -> ToolSpec:
    return ToolSpec(
        name="other",
        description="another tool",
        parameters={"type": "object", "properties": {}},
        run=lambda: Result(ok=True),
    )

def test_list_tools_empty():
    assert ToolRegistry().list_tools() == []

def test_list_tools_keeps_registration_order(registry):
    registry.register(make_other())
    assert [t.name for t in registry.list_tools()] == ["echo", "other"]

def test_list_tools_returns_a_copy(registry):
    tools = registry.list_tools()
    tools.clear()
    assert registry.get("echo") is not None
    assert len(registry.list_tools()) == 1


def run_risky(registry):
    spec = ToolSpec(
        "t",
        "d",
        {"type": "object", "properties": {}},
        lambda: Result(ok=True, output="ran"),
        risky=True,
    )
    registry.register(spec)
    return registry.call(ToolCall("c1", "t", {}))


def test_registry_hands_confirm_to_the_gate():
    assert run_risky(ToolRegistry(confirm=lambda n, a, note: True)) == Result(
        ok=True, output="ran"
    )


def test_registry_without_confirm_blocks_risky_tools():
    result = run_risky(ToolRegistry())
    assert not result.ok
    assert "requires confirmation" in result.error
