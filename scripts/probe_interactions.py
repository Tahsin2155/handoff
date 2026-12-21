import os, json
from google import genai

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"
TOOLS = [{
    "type": "function",
    "name": "echo",
    "description": "Echo a message back.",
    "parameters": {"type": "object",
                   "properties": {"msg": {"type": "string"}},
                   "required": ["msg"]},
}]

def show(label, i):
    print(f"\n=== {label} ===")
    print(json.dumps(i.to_dict(), indent=2))
    print("steps:", [(type(s).__name__, s.type) for s in i.steps])  # attribute access works?
    print("output_text:", repr(i.output_text))

b = client.interactions.create(
    model=MODEL, tools=TOOLS,
    input="Use the echo tool with msg 'hello'.")
show("B one call", b)

c = client.interactions.create(
    model=MODEL, tools=TOOLS,
    input="Call echo twice in the same turn: msg 'first' and msg 'second'.")
show("C parallel", c)

calls = [s for s in c.steps if s.type == "function_call"]
d = client.interactions.create(
    model=MODEL, tools=TOOLS, previous_interaction_id=c.id,
    input=[{"type": "function_result", "name": s.name, "call_id": s.id,
            "result": [{"type": "text",
                        "text": json.dumps({"ok": True, "output": f"done {n}"})}]}
           for n, s in enumerate(calls)])
show("D parallel results back", d)

f0 = client.interactions.create(
    model=MODEL, tools=TOOLS,
    input="Use the echo tool with msg 'boom'.")
call = [s for s in f0.steps if s.type == "function_call"][0]
f = client.interactions.create(
    model=MODEL, tools=TOOLS, previous_interaction_id=f0.id,
    input=[{"type": "function_result", "name": call.name, "call_id": call.id,
            "is_error": True,
            "result": [{"type": "text",
                        "text": json.dumps({"ok": False, "error": "tool crashed"})}]}])
show("F is_error", f)