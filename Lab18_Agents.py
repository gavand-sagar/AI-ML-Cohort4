# =====================================================================
# Lab18 - From Prompts to Agents
# =====================================================================
# An LLM can only write TEXT. So how can it check marks, do maths or save a file?
#
#   1. PROMPT   change the prompt -> the output changes
#   2. FORMAT   ask for a precise format -> get a predictable output
#   3. JSON     make that format JSON -> Python can read it
#   4. TOOL     JSON says WHICH function to run -> Python runs it
#   5. AGENT    put step 4 in a loop until the job is done
#
# Needs:  pip install requests
#         Ollama running locally:  ollama pull gemma3:1b     (demos 1-3)
#                                  ollama pull qwen3:4b      (demos 4-6, better at decisions)
# =====================================================================

import json
import re
import requests

OLLAMA = "http://localhost:11434"
SMALL = "gemma3:1b"                                # fast, good enough to write text
SMART = "qwen3:4b"                                 # slower, but can pick the right tool


def chat(messages, model=SMALL, schema=None, temperature=0.8, max_tokens=400):
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"temperature": temperature,     # 0 = steady, higher = more random
                        "num_predict": max_tokens}}     # stop after this many tokens (saves time)
    if schema:
        body["format"] = schema                    # Ollama forces the output into this JSON shape
    if model.startswith("qwen3"):
        body["think"] = False                      # skip the long "thinking" text, answer directly
    r = requests.post(f"{OLLAMA}/api/chat", json=body)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def ask(prompt, **kw):                             # one question, one answer
    return chat([{"role": "user", "content": prompt}], **kw)


# =====================================================================
# DEMO 1 - Same topic, different prompt -> different output
# =====================================================================
print("\n========== DEMO 1: The prompt changes the output ==========")
for p in ["What is Python?",
          "What is Python? Answer in one short sentence.",
          "What is Python? Explain to a 5 year old in one sentence.",
          "What is Python? Give exactly 3 bullet points, max 5 words each."]:
    print(f"\nPROMPT: {p}\n{ask(p, max_tokens=80)}")   # cut long answers short


# =====================================================================
# DEMO 2 - A precise format -> a predictable output
# =====================================================================
print("\n========== DEMO 2: Loose vs precise format ==========")
review = "The trainer was great and I finally understood neural networks!"
loose = f"What do you think about this review? {review}"


precise = ("Classify the review. Reply with ONLY one word: POSITIVE or NEGATIVE. "
           f"No explanation.\n\nReview: {review}")

print("LOOSE prompt, 3 runs (different every time, code can't use it):")
for _ in range(3):
    print("  ->", ask(loose, max_tokens=30).replace("\n", " "), "...")
print("PRECISE prompt, 3 runs (same shape, code CAN use it):")
for _ in range(3):
    print("  ->", ask(precise))


# =====================================================================
# DEMO 3 - Make that format JSON -> text becomes data
# =====================================================================
print("\n========== DEMO 3: JSON output ==========")
message = "Hi, I am Priya from Pune. I am 24 and I want to join the AI course."
prompt = ('Extract the details from the message. Reply with ONLY JSON like '
          '{"name": "...", "city": "...", "age": 0}\n\nMessage: ' + message)

print("A) Asking nicely in the prompt:")
print(ask(prompt))                                 # often wrapped in ```json ... ``` -> json.loads would crash

# A prompt is a REQUEST, not a guarantee. A schema is enforced while the model writes.
# It guarantees the SHAPE only - the values inside can still be wrong!
PERSON = {"type": "object",
          "properties": {"name": {"type": "string"}, "city": {"type": "string"}, "age": {"type": "integer"}},
          "required": ["name", "city", "age"]}
print("B) Prompt + schema:")
person = json.loads(ask(prompt, schema=PERSON, temperature=0))
print("  ", person)
print(f"   Python can use it now: {person['name']} will be {person['age'] + 1} next year")


# =====================================================================
# DEMO 4 - JSON as a DECISION: the LLM picks a tool, Python runs it
# =====================================================================
print("\n========== DEMO 4: One tool call ==========")
MARKS = {"priya": [18, 15, 20], "rahul": [12, 9, 14], "amit": [20, 19, 17]}


def get_marks(name):
    return str(MARKS.get(name.strip().lower(), f"no student called {name}"))


def calculator(expression):                        # only digits and + - * / ( ) allowed: never eval() raw LLM text
    if not re.fullmatch(r"[\d\s.+\-*/()]+", expression) or "**" in expression:
        return "error: only numbers and + - * / ( ) are allowed"
    return str(round(eval(expression), 2))

def take_user_input(msg):
    return input(msg)

def save_note(text):
    with open("Lab18_notes.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")
    return "saved to Lab18_notes.txt"


TOOLS = {"take_user_input":take_user_input,"get_marks": get_marks, "calculator": calculator, "save_note": save_note,}

SYSTEM = """You are an assistant that solves tasks step by step using tools.

Tools:
- get_marks: input is ONE student name, returns the list of that student's marks
- calculator: input is a maths expression with only numbers and + - * / ( ), like (10+20)/2
- save_note: input is the text to save. ONLY for tasks that contain the word "save" or "note"
- take_user_input: takes input from user 
- finish: input is the final answer for the user, as a full sentence

Reply with ONLY JSON: {"thought": "one short sentence: what is done, what is still left", "action": "tool name", "input": "tool input"}
Rules:
- One action per reply. You will then get the RESULT, and choose the next action.
- Never guess marks and never do maths yourself, use the tools.
- If the task says to save something, call save_note BEFORE finish. Otherwise never call it.
- If a tool finds nothing, use finish and tell the user.
- When every part of the task is done, use finish."""

STEP = {"type": "object",
        "properties": {"thought": {"type": "string", "maxLength": 200},   # short = faster
                       "action": {"type": "string", "enum": list(TOOLS) + ["finish"]},
                       "input": {"type": "string"}},
        "required": ["thought", "action", "input"]}


def decide(messages):                              # the BRAIN: returns a dict, runs nothing
    return json.loads(chat(messages, model=SMART, schema=STEP, temperature=0))


def run_tool(step):                                # the HANDS: plain Python, no AI here
    try:
        return TOOLS[step["action"]](step["input"])
    except Exception as e:
        return f"error: {e}"                       # the LLM reads the error and can try again


step = decide([{"role": "system", "content": SYSTEM},
               {"role": "user", "content": "What marks did Priya get?"}])
print("LLM decided :", step)
print("Python ran  :", run_tool(step))
print("-> The LLM never ran anything. It only wrote JSON. OUR code did the work.")


# =====================================================================
# DEMO 5 - AGENT = the same thing in a LOOP
# =====================================================================
#        +--> LLM decides (JSON) --> Python runs tool --> result goes back --+
#        +-------------------------------------------------------------------+
#                         until action == "finish"
print("\n========== DEMO 5: The agent loop ==========")


def agent(task, max_steps=8):                      # max_steps: a safety stop, so it can't loop forever
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]
    for n in range(1, max_steps + 1):
        step = decide(messages)
        print(f"  step {n}: {step['action']}({step['input']})   # {step['thought']}")
        if step["action"] == "finish":
            return step["input"]
        result = run_tool(step)
        print(f"          result: {result}")
        messages.append({"role": "assistant", "content": json.dumps(step)})   # MEMORY: what it did
        messages.append({"role": "user", "content": f"RESULT: {result}"})     #         what happened
    return "Stopped: too many steps."


for task in ["What is Priya's average mark?",
             "Who has the higher total, Rahul or Amit? Save the answer in my notes."]:
    print("\nTASK:", task)
    print("ANSWER:", agent(task))


# =====================================================================
# DEMO 6 - Your turn: talk to the agent
# =====================================================================
print("\n========== DEMO 6: Try it (empty line to stop) ==========")
while True:
    task = input("\nTask: ").strip()
    if not task:
        break
    print("ANSWER:", agent(task))


# =====================================================================
# TRY IT YOURSELF
# =====================================================================
# 1. Set SMART = "gemma3:1b". Where does the agent go wrong? The JSON is still valid - why?
# 2. Add a tool: today() that returns the date. Update TOOLS and the list in SYSTEM.
# 3. Ask for a student who doesn't exist. What does the agent do with that result?
# 4. Turn Lab17's retrieve() into a tool -> now you have an agent that can do RAG!

print("\nTakeaway:")
print("  - A precise prompt gives predictable output. A schema guarantees the JSON shape, not the facts.")
print("  - JSON is the bridge between the LLM (text) and Python (actions).")
print("  - Agent = LLM + tools + memory + loop.")
