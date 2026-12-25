from handoff.hands import RunResult, run
from handoff.contract import Result, ToolSpec
from pathlib import Path
from handoff.helper_func import truncate

def runresult_to_result(result: RunResult) -> Result:
    return Result(
        ok=(result.exit_code is not None),
        output=f"exit code: {result.exit_code}\n\nstdout:\n{truncate(result.stdout)}\n\nstderr:\n{truncate(result.stderr)}",
        error=result.error
        )

def timeout_clamp(timeout: float) -> float:
    timeout = float(timeout)
    if timeout >= 60.0:
        timeout = 60.0
    elif timeout <= 5.0:
        timeout = 5.0
    return timeout

def make_run_command(binary: str, work_dir: str = "workspace") -> ToolSpec:
    """
    Create a ToolSpec for running shell commands in the specified binary.
    Supported binaries: "powershell"

    arguments:
        binary: The shell binary to use (e.g., "powershell")
        work_dir: The working directory for the shell command (optional)

    returns:
        A ToolSpec object for running shell commands.
    """

    if binary not in ["powershell"]:
        raise ValueError(f"Unsupported shell: {binary}")

    cwd = Path(work_dir).resolve()

    def _preview(args) -> str:
        command = args.get("command", "")
        timeout = args.get("timeout", 30.0)
        timeout = timeout_clamp(timeout)
        return f"Run command in {binary} (starting directory: {cwd}):\n{command}\nTimeout: {timeout} seconds"

    def run_command(command: str, timeout: float = 30.0) -> Result:
        timeout = timeout_clamp(timeout)

        run_result = RunResult(exit_code=None, stdout="", stderr="", error=f"Unsupported shell: {binary}")
        if binary == "powershell":
            run_result = run(
                "powershell", "-nop", "-noni", "-c", "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8;\n", 
                command, 
                "\nif (-not $?) { if ($LASTEXITCODE) { exit $LASTEXITCODE }; exit 1 }; exit 0",
                timeout=timeout,
                cwd=cwd
                )
        return runresult_to_result(run_result)

    return ToolSpec(
        name=binary,
        description=f"Run a command in the shell ({binary}), starting directory : {cwd}",
        parameters={
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The commands to run in the shell"
                },
                "timeout": {
                    "type": "integer",
                    "description": "The timeout for the command in seconds (default: 30.0, min: 5.0, max: 60.0)"
                }
            },
            "required": ["command"]
        },
        run=run_command,
        risky=True,
        preview=_preview
    )
