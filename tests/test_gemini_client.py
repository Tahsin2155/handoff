import json
from types import SimpleNamespace

import pytest

from handoff.contract import Result, ToolSpec
from handoff.model import gemini_client as gc
from handoff.model.base import ModelReply, ToolCall, ToolResponse, TurnInput


# ---------- result_to_text ----------

def test_result_to_text_ok_with_quote_in_output():
    out = gc.result_to_text(Result(ok=True, output='he said "hi"'))
    # json.loads must work: proves it is real JSON, not Python repr
    assert json.loads(out) == {"ok": True, "output": 'he said "hi"'}


def test_result_to_text_failure_has_error_and_no_output_key():
    out = gc.result_to_text(Result(ok=False, error="boom"))
    assert json.loads(out) == {"ok": False, "error": "boom"}


def test_result_to_text_ok_with_empty_output_has_only_ok():
    out = gc.result_to_text(Result(ok=True))
    assert json.loads(out) == {"ok": True}


# ---------- parse_reply ----------
# Fakes mimic SDK 3.12.0 shape: interaction.steps, interaction.output_text,
# step.type, function_call step has .id .name .arguments (dict).

def fn_call(call_id, name, **args):
    return SimpleNamespace(type="function_call", id=call_id, name=name, arguments=args)


def model_output(text):
    part = SimpleNamespace(type="text", text=text)
    return SimpleNamespace(type="model_output", content=[part])


def interaction(steps, output_text=""):
    return SimpleNamespace(steps=steps, output_text=output_text)


def test_parse_reply_text_only():
    reply = gc.parse_reply(interaction([model_output("hello")], output_text="hello"))
    assert isinstance(reply, ModelReply)
    assert reply.text == "hello"
    assert reply.tool_calls == []


@pytest.mark.parametrize("empty", ["", None])  # real responses give ""; None is defensive (SDK model_construct / streaming path)
def test_parse_reply_calls_only_gives_empty_text(empty):
    reply = gc.parse_reply(
        interaction([fn_call("c1", "echo", msg="hi")], output_text=empty)
    )
    assert reply.text == ""  # never None
    assert reply.tool_calls == [ToolCall("c1", "echo", {"msg": "hi"})]


def test_parse_reply_parallel_calls_keep_order():
    reply = gc.parse_reply(
        interaction(
            [
                fn_call("c1", "read_file", path="a.txt"),
                fn_call("c2", "run_shell", cmd="dir"),
                fn_call("c3", "read_file", path="b.txt"),
            ]
        )
    )
    assert [c.call_id for c in reply.tool_calls] == ["c1", "c2", "c3"]
    assert [c.name for c in reply.tool_calls] == ["read_file", "run_shell", "read_file"]
    assert reply.tool_calls[1].args == {"cmd": "dir"}


def test_parse_reply_ignores_thought_and_unknown_steps():
    steps = [
        SimpleNamespace(type="thought", signature="abc"),  # has no id/name/arguments
        fn_call("c1", "echo", msg="hi"),
        SimpleNamespace(type="google_search_call"),         # a type we don't handle
    ]
    reply = gc.parse_reply(interaction(steps))
    assert reply.tool_calls == [ToolCall("c1", "echo", {"msg": "hi"})]


def test_parse_reply_text_and_calls_together():
    reply = gc.parse_reply(
        interaction(
            [model_output("checking"), fn_call("c1", "echo", msg="hi")],
            output_text="checking",
        )
    )
    assert reply.text == "checking"
    assert len(reply.tool_calls) == 1


def test_parse_reply_no_steps():
    reply = gc.parse_reply(interaction([], output_text=None))
    assert reply == ModelReply(text="", tool_calls=[])


# ---------- build_input ----------
# Shapes verified against the real API (probe, 2026-12-20): input is a plain
# string for user text, or a list of function_result items for tool results.
# is_error is NOT verified against the API yet (it is in the design).

def test_build_input_text_only_is_plain_string():
    assert gc.build_input(TurnInput(text="hello")) == "hello"


def test_build_input_single_tool_response():
    turn = TurnInput(tool_responses=[
        ToolResponse("c1", "echo", Result(ok=True, output='say "hi"')),
    ])
    items = gc.build_input(turn)
    assert isinstance(items, list) and len(items) == 1
    item = items[0]
    assert item["type"] == "function_result"
    assert item["call_id"] == "c1"
    assert item["name"] == "echo"
    assert item["is_error"] is False
    # result is a list with one text part whose text is our JSON
    assert [p["type"] for p in item["result"]] == ["text"]
    assert json.loads(item["result"][0]["text"]) == {"ok": True, "output": 'say "hi"'}


def test_build_input_failed_result_sets_is_error():
    turn = TurnInput(tool_responses=[
        ToolResponse("c1", "echo", Result(ok=False, error="tool crashed")),
    ])
    item = gc.build_input(turn)[0]
    assert item["is_error"] is True
    assert json.loads(item["result"][0]["text"]) == {"ok": False, "error": "tool crashed"}


def test_build_input_many_responses_keep_order():
    turn = TurnInput(tool_responses=[
        ToolResponse("c1", "read_file", Result(ok=True, output="a")),
        ToolResponse("c2", "run_shell", Result(ok=False, error="x")),
        ToolResponse("c3", "read_file", Result(ok=True, output="b")),
    ])
    items = gc.build_input(turn)
    assert [i["call_id"] for i in items] == ["c1", "c2", "c3"]
    assert [i["is_error"] for i in items] == [False, True, False]


def test_build_input_text_and_responses_together_is_error():
    turn = TurnInput(text="hi", tool_responses=[ToolResponse("c1", "echo", Result(ok=True))])
    with pytest.raises(ValueError):
        gc.build_input(turn)


def test_build_input_empty_turn_is_error():
    with pytest.raises(ValueError):
        gc.build_input(TurnInput())


# ---------- build_tools (ToolSpec -> Gemini function declarations) ----------
# Declaration shape verified against the real API (probe): flat dict with
# type/name/description/parameters. run and risky are ours; the model never sees them.

ECHO_PARAMS = {
    "type": "object",
    "properties": {"msg": {"type": "string"}},
    "required": ["msg"],
}


def spec(name="echo", description="Echo a message back.", parameters=None, risky=False):
    return ToolSpec(
        name=name,
        description=description,
        parameters=ECHO_PARAMS if parameters is None else parameters,
        run=lambda **kw: Result(ok=True),
        risky=risky,
    )


def test_build_tools_one_spec_exact_shape():
    assert gc.build_tools([spec()]) == [{
        "type": "function",
        "name": "echo",
        "description": "Echo a message back.",
        "parameters": ECHO_PARAMS,
    }]


def test_build_tools_hides_run_and_risky():
    decl = gc.build_tools([spec(risky=True)])[0]
    assert "run" not in decl
    assert "risky" not in decl


def test_build_tools_is_json_serializable():
    json.dumps(gc.build_tools([spec(), spec(name="other")]))  # raises if a callable leaked


def test_build_tools_keeps_order():
    decls = gc.build_tools([spec(name="b"), spec(name="a"), spec(name="c")])
    assert [d["name"] for d in decls] == ["b", "a", "c"]


def test_build_tools_empty_list():
    assert gc.build_tools([]) == []


def test_build_tools_does_not_change_the_specs():
    s = spec()
    gc.build_tools([s])
    assert s.parameters == ECHO_PARAMS
    assert s.name == "echo" and s.risky is False


# ---------- golden tests: real SDK objects built from real captured responses ----------
# Fixtures in tests/fixtures/ are real google-genai 3.12.0 responses
# (model gemini-3.5-flash-lite, captured 2026-12-20; signatures trimmed).
# Interaction lives in a private SDK path, so if a future SDK moves it these
# tests skip instead of breaking everything.

from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def real_interaction(name):
    types_mod = pytest.importorskip("google.genai._gaos.types.interactions")
    data = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return types_mod.Interaction.model_validate(data)


def test_real_plain_text_reply():
    reply = gc.parse_reply(real_interaction("plain_text"))
    assert reply.text.startswith("Hello!")
    assert reply.tool_calls == []


def test_real_single_call_has_empty_text():
    # real call-only turn: thought step first, then function_call, output_text == ""
    reply = gc.parse_reply(real_interaction("one_call"))
    assert reply.text == ""
    assert reply.tool_calls == [
        ToolCall("call_2827736498792125355", "echo", {"msg": "hello"})
    ]


def test_real_parallel_calls_in_order():
    reply = gc.parse_reply(real_interaction("parallel_calls"))
    assert reply.text == ""
    assert [(c.call_id, c.args["msg"]) for c in reply.tool_calls] == [
        ("call_13266513138089856236", "first"),
        ("call_13266513138089853681", "second"),
    ]


def test_real_final_reply_after_tool_results():
    reply = gc.parse_reply(real_interaction("parallel_final"))
    assert "echo twice" in reply.text
    assert reply.tool_calls == []
