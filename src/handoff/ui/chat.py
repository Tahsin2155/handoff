from handoff.core.orchestrator import Orchestrator
from handoff.model.gemini_client import GeminiClient
from handoff.ui.console import console, show_error


def chat(orchestrator: Orchestrator, model: GeminiClient) -> None:
    while True:
        user_input = input("User: ")
        if user_input.lower() in ("exit", "cls"):
            print("Interaction ID:", model.previous_interaction_id)
            break
        if not user_input.strip():
            continue

        try:
            result = orchestrator.run(user_input)
            if result.error:
                show_error(f"Result Error: {result.error}")
        except Exception as e:
            show_error(f"{type(e).__name__}: {e}")

        console.print()
