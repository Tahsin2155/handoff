import pytest
from handoff.core.orchestrator import Orchestrator
from handoff.model.base import ModelReply, ToolCall
from handoff.model.fake_model import FakeModel
from handoff.tools.registry import ToolRegistry

CALL = ModelReply(text="", tool_calls=[ToolCall("c1", "nope", {})])
EMPTY = ModelReply(text="", tool_calls=[])

@pytest.mark.parametrize("script", [[EMPTY], [CALL, EMPTY]], ids=["first", "after_tool"])
def test_empty_reply_ends_the_run(script):
    model = FakeModel(script)

    result = Orchestrator(model, ToolRegistry()).run("hi")

    assert not result.ok
    assert result.error
    assert len(model.turns) == len(script)  # nothing was resent