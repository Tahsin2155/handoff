from handoff.contract import Result
import json
from handoff.contract import ToolSpec
from handoff.model.base import ModelReply, ToolCall, TurnInput
from google import genai
from google.genai._gaos.types.interactions.interaction import Interaction

import time

def result_to_text(result: Result) -> str:
    payload : dict  = {}
    payload["ok"] = result.ok
    if result.output != "":
        payload["output"] = result.output
    if result.error is not None:
        payload["error"] = result.error
    
    return json.dumps(payload)

def parse_reply(interaction: Interaction) -> ModelReply:
    tool_calls = []
    text = interaction.output_text or ""
    for step in interaction.steps:
        if step.type == "function_call":
            tool_calls.append(ToolCall(
                name=step.name,
                args=step.arguments,
                call_id=step.id
            ))
    return ModelReply(
        text=text,
        tool_calls=tool_calls
    )

def build_input(turn: TurnInput) -> str | list[dict]:
    if turn.text == "" and len(turn.tool_responses) == 0:
        raise ValueError("TurnInput must have either text or tool responses")
    elif turn.text != "" and len(turn.tool_responses) > 0:
        raise ValueError("TurnInput cannot have both text and tool responses")

    if turn.text != "":
        return turn.text

    if turn.tool_responses:
        turn_input = []
        for tool_response in turn.tool_responses:
            if tool_response.name == "screenshot" and tool_response.result.ok:
                turn_input.append({
                    "type": "function_result",
                    "call_id": tool_response.call_id,
                    "name": tool_response.name,
                    "result": [
                        {'type': 'image', 'mime_type': 'image/png', 'data': tool_response.result.output}
                    ],
                    "is_error": not tool_response.result.ok
                })
            else:
                turn_input.append({
                    "type": "function_result",
                    "call_id": tool_response.call_id,
                    "name": tool_response.name,
                    "result": [{'type': 'text', 'text': result_to_text(tool_response.result)}],
                    "is_error": not tool_response.result.ok
                })
        return turn_input
    
def build_tools(spec : list[ToolSpec]) -> list[dict]:
    tool_specs = []
    for tool in spec:
        tool_specs.append({
            "type": "function",
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters
        })
    return tool_specs

class GeminiClient:
    def __init__(self, client : genai.Client, model: str, system_instruction: str, tools: list[ToolSpec]):
        self.client = client
        self.model = model
        self.system_instruction = system_instruction
        self.tools = build_tools(tools)
        self.previous_interaction_id = None

    def generate(self, turn : TurnInput) -> ModelReply:
        print("waiting for response...")
        start_time = time.perf_counter()
        interaction: Interaction = self.client.interactions.create(
            model=self.model,
            system_instruction=self.system_instruction,
            tools=self.tools,
            previous_interaction_id=self.previous_interaction_id,
            input=build_input(turn)
        )
        print(f"Response received in {time.perf_counter() - start_time:.6f} seconds\n")
        self.previous_interaction_id = interaction.id
        # print(f"Interaction ID: {self.previous_interaction_id}") # just for some testing purposes
        return parse_reply(interaction)

