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
