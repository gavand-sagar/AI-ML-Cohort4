# Lab18 - From prompts to agents
#
# An LLM can only write text. It cannot open a file or look up marks.
# Today we make it reply in JSON, and our Python code does the work.
#
# pip install requests
# ollama pull gemma3:1b
# ollama pull qwen3:4b

import json
import re
import requests

OLLAMA = "http://localhost:11434"
SMALL = "gemma3:1b"
SMART = "qwen3:4b"     # slower, but better at choosing the right tool


def chat(messages, model=SMALL, schema=None, temperature=0.8, max_tokens=400):
    body = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature, "num_predict": max_tokens},
    }
    if schema:
        body["format"] = schema
    if model.startswith("qwen3"):
        body["think"] = False    # qwen3 writes a long thinking text first, we skip it
    r = requests.post(f"{OLLAMA}/api/chat", json=body)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def ask(prompt, **options):
    return chat([{"role": "user", "content": prompt}], **options)


############################################
# 1. Same question, different prompts

prompts = [
    "What is Python?",
    "What is Python? Answer in one short sentence.",
    "What is Python? Explain to a 5 year old in one sentence.",
    "What is Python? Give exactly 3 bullet points, max 5 words each.",
]
for p in prompts:
    print("\nPrompt:", p)
    print(ask(p, max_tokens=80))


############################################
# 2. Ask for a fixed format
# Run both prompts 3 times and compare.

review = "The trainer was great and I finally understood neural networks!"

loose = f"What do you think about this review? {review}"
precise = f"""Classify the review. Reply with ONLY one word: POSITIVE or NEGATIVE. No explanation.

Review: {review}"""

print("\nLoose prompt:")
for i in range(3):
    print(i + 1, ask(loose, max_tokens=30).replace("\n", " "))

print("\nPrecise prompt:")
for i in range(3):
    print(i + 1, ask(precise))


############################################
# 3. Ask for JSON

message = "Hi, I am Priya from Pune. I am 24 and I want to join the AI course."
prompt = f"""Extract the details from the message. Reply with ONLY JSON like {{"name": "...", "city": "...", "age": 0}}

Message: {message}"""

# The model often adds ```json around the answer, and then json.loads() fails.
print("\nOnly prompt:")
print(ask(prompt))

# With a schema, Ollama allows only this structure.
# The values can still be wrong, so check them if they matter.
person_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "city": {"type": "string"},
        "age": {"type": "integer"},
    },
    "required": ["name", "city", "age"],
}
person = json.loads(ask(prompt, schema=person_schema, temperature=0))
print("\nPrompt + schema:")
print(person)
print(person["name"], "will be", person["age"] + 1, "next year")


############################################
# 4. Tools
# The LLM replies with the name of a function and its input. We run the function.

MARKS = {"priya": [18, 15, 20], "rahul": [12, 9, 14], "amit": [20, 19, 17]}


def get_marks(name):
    return str(MARKS.get(name.strip().lower(), f"no student called {name}"))


def calculator(expression):
    # eval() can run any Python code, so allow only numbers and + - * / ( )
    if not re.fullmatch(r"[\d\s.+\-*/()]+", expression) or "**" in expression:
        return "error: only numbers and + - * / ( ) are allowed"
    return str(round(eval(expression), 2))


def take_user_input(msg):
    return input(msg)


def save_note(text):
    with open("Lab18_notes.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")
    return "saved to Lab18_notes.txt"


TOOLS = {
    "take_user_input": take_user_input,
    "get_marks": get_marks,
    "calculator": calculator,
    "save_note": save_note,
}

SYSTEM = """You are an assistant that solves tasks step by step using tools.

Tools:
- get_marks: input is ONE student name, returns the list of that student's marks
- calculator: input is a maths expression with only numbers and + - * / ( ), like (10+20)/2
- save_note: input is the text to save. ONLY for tasks that contain the word "save" or "note"
- take_user_input: ask the user a question. Use ONLY if the task is missing some information. Input is the question
- finish: input is the final answer for the user, as a full sentence

Reply with ONLY JSON: {"thought": "one short sentence: what is done, what is still left", "action": "tool name", "input": "tool input"}
Rules:
- One action per reply. You will then get the RESULT, and choose the next action.
- Never guess marks and never do maths yourself, use the tools.
- If the task says to save something, call save_note BEFORE finish. Otherwise never call it.
- If a tool finds nothing, use finish and tell the user.
- When every part of the task is done, use finish."""

step_schema = {
    "type": "object",
    "properties": {
        "thought": {"type": "string", "maxLength": 200},
        "action": {"type": "string", "enum": list(TOOLS) + ["finish"]},
        "input": {"type": "string"},
    },
    "required": ["thought", "action", "input"],
}


def decide(messages):
    reply = chat(messages, model=SMART, schema=step_schema, temperature=0)
    return json.loads(reply)


def run_tool(step):
    try:
        tool = TOOLS[step["action"]]
        return tool(step["input"])
    except Exception as e:
        return f"error: {e}"    # the LLM gets this message and can try again


step = decide([
    {"role": "system", "content": SYSTEM},
    {"role": "user", "content": "What marks did Priya get?"},
])
print("\nLLM replied:", step)
print("Tool result:", run_tool(step))


############################################
# 5. Agent
# Same as above, but in a loop. We send every result back to the LLM
# and it chooses the next step, until it says finish.

def agent(task, max_steps=8):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": task},
    ]
    for i in range(max_steps):    # a limit, in case it never says finish
        step = decide(messages)
        print(f"{i + 1}. {step['action']}: {step['input']}")
        print("   thought:", step["thought"])
        if step["action"] == "finish":
            return step["input"]

        result = run_tool(step)
        print("   result:", result)

        # the LLM remembers nothing between calls, so we add each step to messages
        messages.append({"role": "assistant", "content": json.dumps(step)})
        messages.append({"role": "user", "content": f"RESULT: {result}"})
    return "Stopped: too many steps."


tasks = [
    "What is Priya's average mark?",
    "Who has the higher total, Rahul or Amit? Save the answer in my notes.",
]
for task in tasks:
    print("\nTask:", task)
    print("Answer:", agent(task))

while True:
    task = input("\nYour task (Enter to stop): ").strip()
    if not task:
        break
    print("Answer:", agent(task))


############################################
# Practice
# 1. Set SMART = "gemma3:1b" and run again. Where does the agent go wrong?
# 2. Add a tool today() that returns the date. You need to change TOOLS and SYSTEM.
# 3. Ask for the marks of a student who is not in MARKS.
# 4. Make retrieve() from Lab17 a tool, so the agent can search the handbook.
