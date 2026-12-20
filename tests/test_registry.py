import pytest
from handoff.contract import Result, ToolSpec
from handoff.tools.registry import ToolRegistry

def make_echo() -> ToolSpec:
    return ToolSpec(
        name="echo",
        description="repeat text",
        parameters={"type": "object", "properties": {"text": {"type": "string"}}},
        run=lambda text: Result(ok=True, output=text),
    )

@pytest.fixture
def registry():
    r = ToolRegistry()
    r.register(make_echo())
    return r

def test_tool_call(registry):
    result = registry.call("echo", {"text": "Hello, World!"})
    assert result.ok
    assert result.output == "Hello, World!"

def test_register_duplicate(registry):
    with pytest.raises(ValueError):
        registry.register(make_echo())

def test_get_not_registered(registry):
    result = registry.get("nope")
    assert result is None

def test_call_not_registered(registry):
    result = registry.call("nope", {})
    assert not result.ok
    assert "echo" in result.error

def test_call_with_missing_args(registry):
    result = registry.call("echo", {})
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
    
    result = registry.call("faulty", {"error": "trigger"})
    assert not result.ok
    assert "RuntimeError" in result.error
    assert "trigger" in result.error
