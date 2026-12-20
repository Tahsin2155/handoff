from handoff.contract import ToolSpec, Result
from handoff.tools.middleware import execute

class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"Tool with name '{spec.name}' is already registered.")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def call(self, name: str, args: dict) -> Result:
        if (spec := self.get(name)) is None:
            return Result(ok=False, error=f"Tool with name '{name}' is not registered. Registered tools: {list(self._tools.keys())}")

        return execute(spec, args)
