"""Terminal chat with Handoff's tools and memory, using the Gemini Interactions API."""

from datetime import datetime
from pathlib import Path
import logging

from google import genai
from google.genai import types

from handoff.core.orchestrator import Orchestrator
from handoff.model.gemini_client import GeminiClient
from handoff.tools.browser import make_agent_browser
from handoff.tools.desktop import make_agent_desktop
from handoff.tools.files import make_read_file, make_tree_dir, make_write_file
from handoff.tools.memory import (
    make_read_memory_tool,
    make_update_memory_tool,
    make_write_memory_tool,
    make_append_memory_tool,
)
from handoff.tools.registry import ToolRegistry
from handoff.tools.screenshot import make_screenshot_tool
from handoff.tools.shell import make_run_command
from handoff.ui.dialogs import confirm

from handoff.config import load
from handoff.core.context import build_system_prompt

def build_registry(config: dict) -> ToolRegistry:
    registry = ToolRegistry(confirm=confirm)
    for tool in (
        # File tools
        make_tree_dir(work_dir=config["workspace"]),
        make_read_file(work_dir=config["workspace"]),
        make_write_file(work_dir=config["workspace"]),
        # Shell tool
        make_run_command(binary="powershell", work_dir=config["workspace"], default_timeout=config["default_tool_timeout_s"]),
        # Handoff tools
        make_agent_desktop(exe_path=config["desktop_exe"], default_timeout=config["default_tool_timeout_s"]),
        make_agent_browser(exe_path=config["browser_exe"], cdp_port=config["cdp_port"], default_timeout=config["default_tool_timeout_s"]),
        make_screenshot_tool(agent_desktop_exe_path=config["desktop_exe"]),
        # Memory tools
        make_read_memory_tool(config["memory_dir"]),
        make_write_memory_tool(config["memory_dir"]),
        make_update_memory_tool(config["memory_dir"]),
        make_append_memory_tool(config["memory_dir"]),
    ):
        registry.register(tool)
    return registry


def chat(orchestrator: Orchestrator) -> None:
    while True:
        user_input = input("User: ")
        if user_input.lower() in ("exit", "cls"):
            break
        if not user_input.strip():
            continue

        try:
            result = orchestrator.run(user_input)
            if result.error:
                print(f"Result Error: {result.error}")
        except Exception as e:
            print(f"{type(e).__name__}: {e}")

        print("\n")


def main(config: dict) -> None:
    for folder in (config["workspace"], config["memory_dir"]):
        Path(folder).mkdir(exist_ok=True)

    registry = build_registry(config)
    client = genai.Client(http_options=types.HttpOptions(timeout=config["api_timeout_ms"]))
    model = GeminiClient(
        client,
        model=config["model"],
        system_instruction=build_system_prompt(config["memory_dir"], config["cdp_port"], datetime.now()),
        tools=registry.list_tools(),
    )
    chat(Orchestrator(model, registry, config["max_tool_calls"]))


if __name__ == "__main__":

    config = load()

    logging.basicConfig(
        filename=config["log_file"],
        encoding="utf-8",
        level=logging.WARNING,
        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("handoff").setLevel(config["log_level"])
    main(config)
