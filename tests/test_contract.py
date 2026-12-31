import pytest

from handoff.contract import Result, ToolSpec


def make(parameters, name="echo"):
    return ToolSpec(
        name=name,
        description="test tool",
        parameters=parameters,
        run=lambda **kw: Result(ok=True),
    )


# ---------- valid shapes ----------

def test_valid_with_required_and_enum():
    # the shape from the Gemini docs example
    make({
        "type": "object",
        "properties": {
            "brightness": {"type": "integer", "description": "Light level from 0 to 100"},
            "color_temp": {"type": "string", "enum": ["daylight", "cool", "warm"]},
        },
        "required": ["brightness", "color_temp"],
    })


def test_valid_without_required():
    make({"type": "object", "properties": {"msg": {"type": "string"}}})


def test_valid_no_arguments_tool():
    # structurally valid JSON Schema. NOT yet checked against the real API.
    make({"type": "object", "properties": {}})


# ---------- invalid shapes: must fail when the spec is created ----------

@pytest.mark.parametrize("bad", [
    None,
    "string",
    [],
    {},                                                    # no type, no properties
    {"properties": {"a": {"type": "string"}}},             # missing "type"
    {"type": "string", "properties": {}},                  # type is not "object"
    {"type": "object"},                                    # missing "properties"
    {"type": "object", "properties": []},                  # properties is not a dict
    {"type": "object", "properties": {"a": "string"}},     # property is not a dict
    {"type": "object", "properties": {"a": {}}},           # property has no "type"
    {"type": "object", "properties": {"a": {"type": "string"}}, "required": "a"},  # not a list
    {"type": "object", "properties": {"a": {"type": "string"}}, "required": [1]},  # not strings
])
def test_invalid_parameters_raise(bad):
    with pytest.raises(ValueError):
        make(bad)


def test_required_must_name_existing_properties():
    with pytest.raises(ValueError, match="nope"):
        make({"type": "object",
              "properties": {"a": {"type": "string"}},
              "required": ["a", "nope"]})


def test_error_message_names_the_tool():
    with pytest.raises(ValueError, match="my_tool"):
        make({"type": "object"}, name="my_tool")
