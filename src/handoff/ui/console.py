"""Everything Handoff draws on the screen.

Text from the model, files or tools is wrapped in Text or Markdown, so rich
never reads its [brackets] as style tags.
"""
import time
from contextlib import contextmanager

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text

from handoff.contract import Result
from handoff.helper_func import shorten_repr

console = Console()


def show_reply(text: str) -> None:
    console.print("[bold hot_pink]Handoff :[/]")
    console.print(Markdown(text))


def show_tool_call(name: str, args: dict, result: Result) -> None:
    lines = [f"Arguments: {shorten_repr(args)}"]
    if result.output:
        lines += ["Output:", shorten_repr(result.output, n=100)]
    if result.error:
        lines.append(f"Error: {result.error}")

    status, color = ("OK", "green") if result.ok else ("FAILED", "red")
    console.print(Panel(Text("\n".join(lines)), title=Text(f"{name} · {status}"), title_align="left", border_style=color))


def show_confirm(name: str, args: dict, preview: str | None = None) -> None:
    if preview is None:
        lines = [f"Tool {name} is risky and requires confirmation."]
        lines += [f"{key}: {shorten_repr(value)}" for key, value in args.items()]
        preview = "\n".join(lines)
    console.print(Panel(Text(preview), title=Text(f"Confirm {name}"), title_align="left", border_style="yellow"))


def show_error(message: str) -> None:
    console.print(Text(message, style="bold red"))


@contextmanager
def thinking():
    """Spinner while the model answers, then the time it took."""
    start = time.perf_counter()
    with console.status("Thinking..."):
        yield
    console.print(f"[dim]{time.perf_counter() - start:.1f}s[/]")
