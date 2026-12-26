# Gemini imports
from google import genai
from google.genai import types
from handoff.model.gemini_client import GeminiClient

# Handoff orchestration imports
from handoff.core.orchestrator import Orchestrator

# Handoff tool registry imports
from handoff.tools.registry import ToolRegistry

# Handoff UI imports
from handoff.ui.dialogs import confirm

# Handoff file tool imports
from handoff.tools.files import make_read_file, make_tree_dir, make_write_file
from handoff.tools.shell import make_run_command
from handoff.tools.desktop import make_agent_desktop



client = genai.Client(
    http_options=types.HttpOptions(timeout=30_000)  # milliseconds
)

workspace = "workspace"

tool_registry = ToolRegistry(confirm=confirm)
tool_registry.register(make_tree_dir(work_dir=workspace))
tool_registry.register(make_read_file(work_dir=workspace))
tool_registry.register(make_write_file(work_dir=workspace))
tool_registry.register(make_run_command(binary="powershell", work_dir=workspace))
tool_registry.register(make_agent_desktop(exe_path="./bin/agent-desktop-1.4.1.exe"))

model = GeminiClient(client, model="gemini-3.5-flash-lite", system_instruction="You are a helpful assistant that can call tools.\nReport the result of tool call to the user.", tools=tool_registry.list_tools())

orchastrator = Orchestrator(model, tool_registry)

while True:
    user_input = input("User: ")
    if user_input.lower() in ["exit", "quit"]:
        break

    if not user_input.strip():
        continue

    try:
        result = orchastrator.run(user_input)
        if result.error:
            print(f"Result Error: {result.error}")
    except Exception as e:
        print(f"{type(e).__name__}: {e}")

    print("\n")

