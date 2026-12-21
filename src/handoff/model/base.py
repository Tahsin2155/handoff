from dataclasses import dataclass, field
from typing import Protocol
from handoff.contract import Result

@dataclass
class ToolCall:
    call_id : str
    name : str
    args : dict

@dataclass
class ModelReply:
    text : str = ""
    tool_calls : list[ToolCall] = field(default_factory=list)

@dataclass
class ToolResponse:
    call_id : str
    name : str
    result: Result

@dataclass
class TurnInput:
    text : str = ""
    tool_responses : list[ToolResponse] = field(default_factory=list)

class ModelClient(Protocol):
    def generate(self, turn: TurnInput) -> ModelReply:
        ...
