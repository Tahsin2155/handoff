from dataclasses import dataclass
from collections.abc import Callable

@dataclass
class Result:
    ok: bool
    output: str = ""
    error: str | None = None

@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict
    run: Callable[..., Result]
    risky: bool = False