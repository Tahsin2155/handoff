import pytest
from handoff.model.base import ModelReply, ToolCall

def test_fresh_reply():
    reply1 = ModelReply()
    reply2 = ModelReply()
    reply1.tool_calls.append(ToolCall(call_id="1", name="tool1", args={"arg": "value"}))

    assert reply1.tool_calls != reply2.tool_calls
