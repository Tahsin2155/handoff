from handoff.hands import run, RunResult
from handoff.contract import Result, ToolSpec
from pathlib import Path
import re
from handoff.helper_func import timeout_clamp, blocked_message
from handoff.ui.dialogs import confirm

NOT_LISTENING = (
    "Nothing is listening on the debugging port: the browser isn't running with remote debugging. "
    "Don't try another way. Ask the user to turn it on, then retry once."
)
NOT_ALLOWED = (
    "Likely the user didn't click Allow in time. "
    "Don't try another way. Ask the user to click Allow, then retry once."
)


# Commands that only read or act on the open page. Anything else asks first.
SAFE_COMMANDS = {
    "open", "goto", "read", "snapshot", "click", "dblclick", "type", "fill", "press",
    "keyboard", "hover", "focus", "check", "uncheck", "select", "drag", "scroll",
    "scrollintoview", "wait", "get", "is", "find", "back", "forward", "reload", "tab",
    "close", "skills", "-h", "--help",
}
SAFE_FLAGS = {
    "--", "-h", "--help", "-i", "--interactive", "-c", "--compact", "-d", "--depth",
    "-s", "--selector", "--outline", "--filter", "--all", "--json", "--by", "--name",
    "--exact", "--text", "--url", "--load",
}
# URL schemes that reach local files, run script or open browser internals.
UNSAFE_URL = re.compile(r"\s*(file|javascript|data|chrome|edge|view-source):", re.IGNORECASE)


def needs_confirm(args: list[str]) -> bool:
    if not args:
        return False
    if args[0] not in SAFE_COMMANDS:
        return True
    return any(
        (arg.startswith("-") and arg not in SAFE_FLAGS) or UNSAFE_URL.match(arg)
        for arg in args
    )


def cdp_hint(stderr: str) -> str:
    # Refused connections read "Connection refused" (Linux) or "os error 10061" (Windows).
    refused = "Connection refused" in stderr or "os error 10061" in stderr
    return NOT_LISTENING if refused else NOT_ALLOWED


def to_result(run_result: RunResult) -> Result:
    if run_result.error is None:
        ok = run_result.exit_code == 0
        output = run_result.stdout + ("\n" + run_result.stderr if run_result.stderr and ok else "")

        error = None if ok else (run_result.stderr if run_result.stderr else f"Exit code: {run_result.exit_code}")

        return Result(ok=ok, output=output, error=error)

    return Result(ok=False, output="", error=run_result.error)


def make_agent_browser(exe_path: str, cdp_port: int | None = None, default_timeout: float = 30.0) -> ToolSpec:

    default_timeout = int(timeout_clamp(default_timeout))

    binary = Path(exe_path).resolve()

    if not binary.is_file():
        raise FileNotFoundError(f"Executable not found at path: {exe_path}")

    def agent_browser(args: list[str], timeout: float = default_timeout) -> Result:

        if needs_confirm(args):
            if (answer := confirm(
                "agent-browser",
                {},
                "This agent-browser command can do more than browse: it may run code or "
                "programs, read or write files, or use saved logins.\n"
                f"Arguments: {' '.join(args)}\n\n"
                "Allow it?",
            )) is not True:
                return Result(ok=False, error=blocked_message("agent-browser", answer))

        if cdp_port is not None:
            args = ["--cdp", str(cdp_port)] + args

        run_result = run(str(binary), *args, timeout=timeout_clamp(timeout))

        if ("CDP connection failed" in run_result.stderr) and (cdp_port is not None):
            run_result.stderr = cdp_hint(run_result.stderr) + "\n" + run_result.stderr

        result = to_result(run_result)

        if not ((("--help" in args) or ("-h" in args)) or ("skills" in args)):
            if (lent := len(result.output)) > 15000:
                result.output = (f"Output too long: {lent} characters (> 15000); consider using valid options to get a smaller output or use `--help` to see available options.\n`snapshot -i` (interactive only), `-c` (compact), `-d <n>` (depth), `-s <selector>` (one part of the page), `read --outline`, `read --filter \"<heading>\"")
        

        return result

    return ToolSpec(
        name="agent_browser",
        description="A tool to run agent_browser commands. Basic loop: open a page, run `snapshot -i` to discover interactable `@e1` refs, act on those refs, then snapshot again. Page text -> read (not eval). Long page -> read --outline, then read --filter \"<heading>\". To interact -> snapshot -i, act on refs. Use `--help` to see the available options and use `skills get core` for the core browser skill.",
        run=agent_browser,
        parameters={
            "type": "object",
            "properties": {
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Arguments to pass to the agent_browser command",
                },
                "timeout": {
                    "type": "integer",
                    "description": f"Timeout in seconds for the command execution. Defaults to {default_timeout} seconds. Minimum is 5 seconds, maximum is 60 seconds.",
                    "default": default_timeout,
                }
            },
            "required": ["args"],
        }
    )
