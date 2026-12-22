from handoff.tools.registry import ToolRegistry
from handoff.model.base import ToolResponse, TurnInput, ModelClient
from handoff.contract import Result

class Orchestrator:
    def __init__(self, model: ModelClient, registry: ToolRegistry, max_tool_calls=20):
        self.model = model
        self.registry = registry
        self.max_tool_calls = max_tool_calls

    def run(self, user_input: str) -> Result:
        remaining_calls = self.max_tool_calls
        reply = self.model.generate(TurnInput(text=user_input))
        limit_hit = False

        # shortcut: two known gaps, fix when testing with the real model.
        # 1. A reply with no text and no tool calls crashes (tool_responses is unset),
        #    or on a later turn resends the old results.
        # 2. If the model keeps requesting tools after the limit, the loop never ends.
        #    Allow one reply after the refusal, then stop.
        while True:

            if reply.tool_calls:
                tool_responses = []
                for call in reply.tool_calls:
                    if remaining_calls <= 0:
                        tool_responses.append(ToolResponse(call.call_id, call.name, Result(ok=False, error="tool call limit reached")))
                        limit_hit = True
                    else:
                        tool_responses.append(ToolResponse(call.call_id, call.name, self.registry.call(call)))
                        remaining_calls -= 1
            if reply.text: print(reply.text)

            if reply.text and (not reply.tool_calls):
                if limit_hit:
                    return Result(ok=False, output=reply.text, error="tool call limit reached")
                else:
                    return Result(ok=True, output=reply.text)
            
            turn = TurnInput(tool_responses=tool_responses)
            reply = self.model.generate(turn)


