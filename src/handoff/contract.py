from dataclasses import dataclass
from collections.abc import Callable

@dataclass
class Result:
    ok: bool
    output: str = ""
    error: str | None = None

def validate_tool_params(parameters: dict, tool_name: str = "tool"):
    """
    demo of how the parameters dict should be structured:
    {
        "type": "object",
        "properties": {
            "input_text": {
                "type": "string",
                "description": "The text to echo."
            }
        },
        "required": ["input_text"]
    }
    """
    def invalid(message: str):
        raise ValueError(f"Tool '{tool_name}': {message}")

    if not isinstance(parameters, dict):
        invalid("Parameters must be a dictionary.")
    if parameters.get("type") != "object":
        invalid("Parameters must be of type 'object'.")
    if not isinstance(parameters.get("properties"), dict):
        invalid("Parameters must have a 'properties' dictionary.")
    for property in parameters["properties"].values():
        if not isinstance(property, dict):
            invalid("Each property must be a dictionary.")
        if "type" not in property:
            invalid("Each property must have a 'type' field.")
    if "required" in parameters:
        if not isinstance(parameters["required"], list):
            invalid("'required' must be a list.")
        for req in parameters["required"]:
            if not isinstance(req, str):
                invalid("Each required property must be a string.")
            if req not in parameters["properties"]:
                invalid(f"Required property '{req}' is not defined in properties.")
    return

@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict
    run: Callable[..., Result]
    risky: bool = False
    preview: Callable[[dict], str] | None = None

    def __post_init__(self):
        validate_tool_params(self.parameters, self.name)
