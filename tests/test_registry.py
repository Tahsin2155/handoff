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