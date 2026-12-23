from google import genai
from handoff.tools.registry import ToolRegistry
from handoff.tools.files import make_read_file, make_tree_dir
from handoff.model.gemini_client import GeminiClient
from handoff.core.orchestrator import Orchestrator

client = genai.Client()

workspace = "workspace"

tool_registry = ToolRegistry()
tool_registry.register(make_tree_dir(work_dir=workspace))
tool_registry.register(make_read_file(work_dir=workspace))

model = GeminiClient(client, model="gemini-3.1-flash-lite", system_instruction="You are a helpful assistant that can call tools.\nReport the result of tool call to the user.", tools=tool_registry.list_tools())

orchastrator = Orchestrator(model, tool_registry)

while True:
    user_input = input("User: ")
    if user_input.lower() in ["exit", "quit"]:
        break
    result = orchastrator.run(user_input)
    print(result, "\n")

