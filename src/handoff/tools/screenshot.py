from handoff.contract import Result, ToolSpec
from handoff.hands import run, RunResult
import json


def to_result(run_result: RunResult) -> Result:
    """ok=True only when output is a base64 image."""
    if run_result.error is not None:
        return Result(ok=False, error=run_result.error)

    if run_result.exit_code == 0:
        try:
            data = json.loads(run_result.stdout)["data"]["data"]
        except (json.JSONDecodeError, KeyError, TypeError):
            data = None

        if isinstance(data, str) and data:
            return Result(ok=True, output=data)

    reason = run_result.stderr or run_result.stdout or f"Exit code: {run_result.exit_code}"
    return Result(ok=False, error=reason)


def make_screenshot_tool(agent_desktop_exe_path: str = "./bin/agent-desktop-1.4.1.exe"):
    def _preview(args) -> str:
        return f"The model is about to take a screenshot with the following arguments: {args}. This action may capture sensitive information on the screen."

    def screenshot(args: list[str] | None = None) -> Result:
        return to_result(run(agent_desktop_exe_path, "screenshot", *(args or [])))

    return ToolSpec(
        name="screenshot",
        description="Takes a screenshot to take a look of the screen. Before the first screenshot use `--help` to see the available options.",
        run=screenshot,
        parameters={
            "type": "object",
            "properties": {
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Additional arguments to pass to the screenshot command."
                }
            },
        },
        risky=True,
        preview=_preview
    )