import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from handoff.contract import Result, ToolSpec
from handoff.model import gemini_client as gc
from handoff.model.base import ModelReply, ToolCall, ToolResponse, TurnInput

# GeminiClient(client, model, system_instruction, tools) with generate(turn) -> ModelReply.
# The SDK client is faked: tests record the exact keyword arguments of
# client.interactions.create(...). Keyword names checked against google-genai 3.12.0:
# model, input, previous_interaction_id, system_instruction, tools.
# On the first call previous_interaction_id may be left out OR passed as None:
# captured the real HTTP body, the SDK drops None. Wrong keyword names
# (e.g. system_instructions, turn_input) raise TypeError inside the SDK.

PARAMS = {"type": "object", "properties": {"msg": {"type": "string"}}, "required": ["msg"]}
FIXTURES = Path(__file__).parent / "fixtures"


def spec(name="echo"):
    return ToolSpec(name=name, description="Echo a message back.",
                    parameters=PARAMS, run=lambda **kw: Result(ok=True))


def fake_interaction(id_, text="ok", call_ids=()):
    steps = [SimpleNamespace(type="function_call", id=c, name="echo", arguments={"msg": c})
             for c in call_ids]
    return SimpleNamespace(id=id_, output_text=text, steps=steps)


class FakeSDK:
    """Stands in for genai.Client: client.interactions.create(**kwargs)."""

    def __init__(self, *script):
        self.script = list(script)   # interactions to return, or exceptions to raise
        self.calls = []              # kwargs of every create() call
        self.interactions = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make(sdk, tools=None):
    return gc.GeminiClient(client=sdk, model="test-model",
                           system_instruction="be brief",
                           tools=[spec()] if tools is None else tools)


def results_turn(*call_ids):
    return TurnInput(tool_responses=[
        ToolResponse(c, "echo", Result(ok=True, output="done")) for c in call_ids
    ])


def test_first_call_sends_everything_and_has_no_previous_id():
    sdk = FakeSDK(fake_interaction("i1"))
    make(sdk).generate(TurnInput(text="hi"))
    assert len(sdk.calls) == 1
    call = sdk.calls[0]
    assert call["model"] == "test-model"
    assert call["input"] == "hi"
    assert call["system_instruction"] == "be brief"
    assert call["tools"] == gc.build_tools([spec()])
    assert call.get("previous_interaction_id") is None  # absent or None


def test_second_call_chains_to_the_first_interaction_id():
    sdk = FakeSDK(fake_interaction("i1", call_ids=["c1"]), fake_interaction("i2"))
    client = make(sdk)
    client.generate(TurnInput(text="hi"))
    client.generate(results_turn("c1"))
    assert sdk.calls[1]["previous_interaction_id"] == "i1"


def test_chain_follows_the_latest_id_over_three_turns():
    sdk = FakeSDK(fake_interaction("i1"), fake_interaction("i2"), fake_interaction("i3"))
    client = make(sdk)
    for text in ("a", "b", "c"):
        client.generate(TurnInput(text=text))
    assert [c.get("previous_interaction_id") for c in sdk.calls] == [None, "i1", "i2"]


def test_tools_and_system_instruction_are_resent_every_turn():
    sdk = FakeSDK(fake_interaction("i1"), fake_interaction("i2"))
    client = make(sdk)
    client.generate(TurnInput(text="a"))
    client.generate(TurnInput(text="b"))
    for call in sdk.calls:
        assert call["tools"] == gc.build_tools([spec()])
        assert call["system_instruction"] == "be brief"
        assert call["model"] == "test-model"


def test_tool_results_turn_uses_build_input():
    sdk = FakeSDK(fake_interaction("i1", call_ids=["c1", "c2"]), fake_interaction("i2"))
    client = make(sdk)
    client.generate(TurnInput(text="go"))
    turn = results_turn("c1", "c2")
    client.generate(turn)
    assert sdk.calls[1]["input"] == gc.build_input(turn)


def test_returns_the_parsed_reply():
    sdk = FakeSDK(fake_interaction("i1", text="working", call_ids=["c1"]))
    reply = make(sdk).generate(TurnInput(text="go"))
    assert reply == ModelReply(text="working",
                               tool_calls=[ToolCall("c1", "echo", {"msg": "c1"})])


def test_real_captured_reply_goes_through_generate():
    types_mod = pytest.importorskip("google.genai._gaos.types.interactions")
    data = json.loads((FIXTURES / "one_call.json").read_text(encoding="utf-8"))
    sdk = FakeSDK(types_mod.Interaction.model_validate(data))
    reply = make(sdk).generate(TurnInput(text="Use the echo tool with msg 'hello'."))
    assert reply.text == ""
    assert reply.tool_calls == [ToolCall("call_2827736498792125355", "echo", {"msg": "hello"})]


def test_api_error_propagates_and_does_not_break_the_chain():
    sdk = FakeSDK(fake_interaction("i1"), RuntimeError("api down"), fake_interaction("i3"))
    client = make(sdk)
    client.generate(TurnInput(text="a"))
    with pytest.raises(RuntimeError, match="api down"):
        client.generate(TurnInput(text="b"))
    client.generate(TurnInput(text="c"))
    assert sdk.calls[2]["previous_interaction_id"] == "i1"  # failed call left no new id


def test_bad_turn_raises_before_calling_the_api():
    sdk = FakeSDK(fake_interaction("i1"))
    with pytest.raises(ValueError):
        make(sdk).generate(TurnInput())  # empty turn
    assert sdk.calls == []


def test_two_clients_do_not_share_the_chain():
    sdk_a = FakeSDK(fake_interaction("a1"))
    sdk_b = FakeSDK(fake_interaction("b1"))
    make(sdk_a).generate(TurnInput(text="x"))
    make(sdk_b).generate(TurnInput(text="y"))
    assert sdk_b.calls[0].get("previous_interaction_id") is None
