# Lab19 - Agent that uses our MCP server
#
# Same loop as Lab18, but the tools are in Lab19_mcp_server.py
#
# pip install "mcp>=2" requests
# ollama pull qwen3:4b

import asyncio
import json
import sys
from pathlib import Path

import requests
from mcp import Client, StdioServerParameters

OLLAMA = "http://localhost:11434"
LLM = "qwen3:4b"

# This is how the client starts the server: python Lab19_mcp_server.py
SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "Lab19_mcp_server.py")],
)


# In Lab18 we typed the list of tools in the prompt. Here we build it from the server's list.
def build_system(tools):
    tool_list = ""
    for t in tools:
        inputs = json.dumps(t.input_schema.get("properties", {}))
        tool_list += f"- {t.name}: {t.description} Input: {inputs}\n"

    return f"""You are an assistant that solves tasks step by step using tools.

Tools:
{tool_list}- finish: give the final answer to the user, as a full sentence. Input: {{"answer": "..."}}

Reply with ONLY JSON: {{"thought": "one short sentence: what is done, what is left", "action": "tool name", "input": {{...}}}}
Rules:
- One action per reply. You will then get the RESULT, and choose the next action.
- Never guess marks and never do maths yourself, use the tools.
- If the task says to save something, call save_note BEFORE finish. Otherwise never call it.
- If a tool finds nothing, use finish and tell the user.
- When every part of the task is done, use finish."""


# Every tool has different inputs, so we make one schema per tool.
# anyOf means the reply must match one of them.
def build_schema(tools):
    inputs = {t.name: t.input_schema for t in tools}
    inputs["finish"] = {
        "type": "object",
        "properties": {"answer": {"type": "string"}},
        "required": ["answer"],
    }

    options = []
    for name, input_schema in inputs.items():
        options.append({
            "type": "object",
            "properties": {
                "thought": {"type": "string", "maxLength": 200},
                "action": {"type": "string", "enum": [name]},
                "input": input_schema,
            },
            "required": ["thought", "action", "input"],
        })
    return {"anyOf": options}


def decide(messages, schema):
    body = {
        "model": LLM,
        "messages": messages,
        "stream": False,
        "think": False,
        "format": schema,
        "options": {"temperature": 0, "num_predict": 400},
    }
    r = requests.post(f"{OLLAMA}/api/chat", json=body)
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])


# The MCP client is async, so we write await before every call to the server.
async def call_tool(client, name, args):
    result = await client.call_tool(name, args)
    return "\n".join(c.text for c in result.content if c.type == "text")


async def agent(client, tools, task, max_steps=12):
    schema = build_schema(tools)
    messages = [
        {"role": "system", "content": build_system(tools)},
        {"role": "user", "content": task},
    ]
    for i in range(max_steps):
        step = decide(messages, schema)
        print(f"{i + 1}. {step['action']}: {step['input']}")
        print("   thought:", step["thought"])
        if step["action"] == "finish":
            return step["input"]["answer"]

        result = await call_tool(client, step["action"], step["input"])
        print("   result:", result)

        messages.append({"role": "assistant", "content": json.dumps(step)})
        messages.append({"role": "user", "content": f"RESULT: {result}"})
    return "Stopped: too many steps."


async def main():
    async with Client(SERVER) as client:
        # 1. Ask the server which tools it has
        tools = (await client.list_tools()).tools
        print("Tools on the server:")
        for t in tools:
            print("-", t.name, ":", t.description)

        # 2. Call one tool ourselves, without the LLM
        print("\nPriya's marks:", await call_tool(client, "get_marks", {"name": "Priya"}))

        # 3. Let the agent use the tools
        tasks = [
            "What is Priya's average mark?",
            "Who has the higher total, Rahul or Amit? Save the answer in my notes.",
        ]
        for task in tasks:
            print("\nTask:", task)
            print("Answer:", await agent(client, tools, task))

        while True:
            task = input("\nYour task (Enter to stop): ").strip()
            if not task:
                break
            print("Answer:", await agent(client, tools, task))


asyncio.run(main())
