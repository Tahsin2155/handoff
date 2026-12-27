import base64
from google import genai

client = genai.Client()
MODEL = "gemini-3.5-flash-lite"
TOOLS = [{"type": "function", "name": "screenshot",
          "description": "Capture the screen.",
          "parameters": {"type": "object", "properties": {}}}]

first = client.interactions.create(model=MODEL, tools=TOOLS,
    input="Take a screenshot and tell me what text is in it.")
call = [s for s in first.steps if s.type == "function_call"][0]
data = base64.b64encode(open("shot.png", "rb").read()).decode("ascii")

second = client.interactions.create(model=MODEL, tools=TOOLS,
    previous_interaction_id=first.id,
    input=[{"type": "function_result", "name": call.name, "call_id": call.id,
            "result": [{"type": "text", "text": "screenshot attached"},
                       {"type": "image", "mime_type": "image/png", "data": data}]}])
print(second.output_text)