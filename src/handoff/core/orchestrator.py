from handoff.tools.registry import ToolRegistry
from handoff.model.base import ToolResponse, TurnInput, ModelClient
from handoff.contract import Result
from handoff.helper_func import shorten_repr

def _log_tool_call(call, resp: Result):
    details = [
        f"\n--- Tool: {call.name} - {call.call_id} ---",
        f"Arguments: {shorten_repr(call.args)}",
        f"Status: {'OK' if resp.ok else 'FAILED'}",
    ]
    if resp.output:
        details.extend(["Output:", shorten_repr(resp.output, n=100)])
    if resp.error:
        details.append(f"Error: {resp.error}")
    print("\n".join(details))

class Orchestrator:
    def __init__(self, model: ModelClient, registry: ToolRegistry, max_tool_calls=20):
        self.model = model
        self.registry = registry
        self.max_tool_calls = max_tool_calls

    def run(self, user_input: str) -> Result:
        remaining_calls = self.max_tool_calls
        reply = self.model.generate(TurnInput(text=user_input))
        limit_hit = False

        while True:

            tool_responses = []
            if reply.tool_calls:

                if limit_hit:
                    return Result(ok=False, output=(reply.text if reply.text else "The model exceeded the tool call limit, but still tried to continue make tool calls. \n**Orchestration loop stopped forcefully**"), error="tool call limit reached")
                
                for call in reply.tool_calls:
                    if remaining_calls <= 0:
                        tool_responses.append(resp:=ToolResponse(call.call_id, call.name, Result(ok=False, error="tool call limit reached"))) # remove `resp:=` later, just for development phase
                        limit_hit = True

                    else:
                        tool_responses.append(resp:=ToolResponse(call.call_id, call.name, self.registry.call(call))) # remove `resp:=` later, just for development phase
                        remaining_calls -= 1

                    _log_tool_call(call, resp.result) # remove `_log_tool_call` later, just for development phase

            if reply.text:
                print(f"\n--- Assistant ---\n{reply.text}\n")

            if reply.text and (not reply.tool_calls):
                if limit_hit:
                    return Result(ok=False, output=reply.text, error="tool call limit reached")
                else:
                    return Result(ok=True, output=reply.text)

            if (not reply.text) and (not reply.tool_calls):
                return Result(ok=False, error="model returned empty reply")
            
            turn = TurnInput(tool_responses=tool_responses)
            reply = self.model.generate(turn)


