from rich.console import Console
from rich.markdown import Markdown
from rich.text import Text

console = Console()

console.print("[bold green]Handoff[/] is ready")   # tags set the style
console.print("keep [this] text")                  # watch what happens
console.print(Text("keep [this] text"))            # shown as is
console.print(Markdown("**bold**\n\n- one\n- two"))
