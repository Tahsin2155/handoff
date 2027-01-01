from dataclasses import dataclass
import subprocess

@dataclass
class RunResult:
    exit_code: int | None
    error: str | None
    stdout: str = ""
    stderr: str = ""

def run(binary:str, *args: str, timeout: float = 5.0, cwd: str | None = None)-> RunResult:
    timeout = float(timeout)
    try:
        p = subprocess.Popen(
            [binary, *args],
            stdin=subprocess.DEVNULL,  # a child must never read what the user types
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            cwd=cwd,
        )
        out, err = p.communicate(timeout=timeout)

        return RunResult(
            exit_code=p.returncode,
            error=None,
            stdout=out,
            stderr=err
        )

    except subprocess.TimeoutExpired:
        run('taskkill', '/F', '/T', '/PID', str(p.pid))
        return RunResult(
            exit_code=None,
            error=f"timed out after {timeout} seconds",
        )

    except FileNotFoundError:
        return RunResult(
            exit_code=None,
            error=f"binary not found <{binary}>",
        )