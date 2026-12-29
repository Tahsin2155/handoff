from handoff.hands import run, RunResult
from handoff.contract import Result
from pathlib import Path
import json

from handoff.contract import ToolSpec
from handoff.helper_func import blocked_message, timeout_clamp
from handoff.ui.dialogs import confirm


def to_result(run_result: RunResult) -> Result:
    if run_result.exit_code is not None:
        try:
            desktop_out = json.loads(run_result.stdout)

            ok = desktop_out.get("ok")
            if ok:
                output = json.dumps(desktop_out.get("data"))
                error=None
            else:
                output = desktop_out.get("error").get("suggestion", "")
                err = desktop_out.get("error")
                error = f"CODE: {err.get('code')}\nMESSAGE: {err.get('message')}\nRETRY: {err.get("disposition").get('retry')}\nDELIVERY: {err.get('disposition').get('delivery')}"

            return Result(ok=ok, output=output, error=error)

        except json.JSONDecodeError:
            return Result(ok=run_result.exit_code == 0, output=run_result.stdout, error=run_result.stderr)
    
    else:
        ok = run_result.exit_code == 0
        output = run_result.stdout
        error = str(run_result.error) + "\n" + run_result.stderr

        return Result(ok=ok, output=output, error=error)

def make_agent_desktop(exe_path: str = "./bin/agent-desktop-1.4.1.exe", default_timeout: float = 30.0) -> ToolSpec:

    default_timeout = int(timeout_clamp(default_timeout))

    exe = Path(exe_path).resolve()

    if not exe.exists():
        raise FileNotFoundError(f"Executable not found at {exe}")
    if not exe.is_file():
        raise ValueError(f"Path {exe} is not a file")

    def run_agent_desktop(args: list[str], timeout: int = default_timeout) -> Result:

        if "--force" in args:
            if (answer := confirm("agent-desktop", {}, f"The `--force` flag is being used in 'agent-desktop'. This may lead to unintended consequences. args: {' '.join(args)}")) is not True:
                return Result(ok=False, error=blocked_message("agent-desktop", answer))
        
        if "--headed" in args:
            if (answer := confirm("agent-desktop", {}, f"The `--headed` flag is being used in 'agent-desktop'. This may cause the application to display a user interface or interrupt your current workflow. args: {' '.join(args)}")) is not True:
                return Result(ok=False, error=blocked_message("agent-desktop", answer))

        result = run(str(exe), *args, timeout=timeout_clamp(timeout))

        if "skills" in args:
            return to_result(result)

        result = to_result(result)

        if (lent := len(result.output)) > 15000:
            result.output = (f"Output too long: {lent} characters (> 15000); consider using valid options to get a smaller output or use `--help` to see available options.")

        return result

    return ToolSpec(
        name='agent_desktop',
        description='A tool for interacting with desktop applications. It can capture snapshots of application windows, retrieve UI elements, and perform actions on them. (Use `--help` for more information. Use `skills` to see available skills.)',
        run=run_agent_desktop,
        parameters={
            "type": "object",
            "properties": {
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Arguments to pass to the agent-desktop executable. For example, ['snapshot', '--app', 'code.exe']."
                },
                "timeout": {
                    "type": "integer",
                    "description": f"Timeout in seconds for the agent-desktop command. Defaults to {default_timeout} seconds. Minimum is 5 seconds, maximum is 60 seconds.",
                    "default": default_timeout
                }
            },
            "required": ["args"]
        }
    )
