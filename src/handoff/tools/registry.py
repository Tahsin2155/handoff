from handoff.contract import ToolSpec, Result
from handoff.model.base import ToolCall
from handoff.tools.middleware import execute

class ToolRegistry:
    def __init__(self, confirm=None):
        self._tools = {}
        self.confirm = confirm

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"Tool with name '{spec.name}' is already registered.")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def call(self, tool: ToolCall) -> Result:
        if (spec := self.get(tool.name)) is None:
            return Result(ok=False, error=f"Tool with name '{tool.name}' is not registered. Registered tools: {list(self._tools.keys())}")

        return execute(spec, tool.args, confirm=self.confirm)

    def list_tools(self) -> list[ToolSpec]:
        return list(self._tools.values())
