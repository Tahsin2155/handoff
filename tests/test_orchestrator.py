from handoff.contract import Result
from handoff.core.orchestrator import Orchestrator
from handoff.model.base import ModelReply, ToolCall, ToolResponse, TurnInput
from handoff.model.fake_model import FakeModel


def test_plain_reply(registry):
    model = FakeModel([ModelReply(text="hello")])

    result = Orchestrator(model, registry).run("hi")

    assert result == Result(ok=True, output="hello")
    assert model.turns == [TurnInput(text="hi")]


def test_one_tool_call_then_text(registry):
    model = FakeModel([
        ModelReply(tool_calls=[ToolCall("c1", "echo", {"text": "ping"})]),
        ModelReply(text="done"),
    ])

    result = Orchestrator(model, registry).run("echo ping")

    assert result == Result(ok=True, output="done")
    assert model.turns == [
        TurnInput(text="echo ping"),
        TurnInput(tool_responses=[ToolResponse("c1", "echo", Result(ok=True, output="ping"))]),
    ]


def test_limit_runs_up_to_the_limit(registry):
    ran = []
    registry.get("echo").run = lambda text: ran.append(text) or Result(ok=True, output=text)
    model = FakeModel([
        ModelReply(tool_calls=[ToolCall(i, "echo", {"text": i}) for i in ("c1", "c2", "c3")]),
        ModelReply(text="Limit hit. Continue?"),
    ])

    result = Orchestrator(model, registry, max_tool_calls=2).run("echo three times")

    assert ran == ["c1", "c2"]
    assert len(model.turns) == 2
    assert model.turns[1] == TurnInput(tool_responses=[
        ToolResponse("c1", "echo", Result(ok=True, output="c1")),
        ToolResponse("c2", "echo", Result(ok=True, output="c2")),
        ToolResponse("c3", "echo", Result(ok=False, error="tool call limit reached")),
    ])
    assert result == Result(ok=False, output="Limit hit. Continue?", error="tool call limit reached")
