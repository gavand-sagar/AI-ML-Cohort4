# Lab19 - MCP server
#
# These are the same tools as Lab18, moved to their own program.
# Now our agent and Claude Desktop can both use them.
# Notes for this lab are in Lab19_claude_desktop.md
#
# pip install "mcp>=2"
#
# You don't need to run this file. The agent or Claude Desktop starts it.
# Don't use print() here, it breaks the messages between server and client.

import re
from pathlib import Path
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("cohort4-marks")

MARKS = {"priya": [18, 15, 20], "rahul": [12, 9, 14], "amit": [20, 19, 17]}

# Claude Desktop starts this file from another folder, so use the full path
NOTES = Path(__file__).parent / "Lab19_notes.txt"


# The LLM sees only the function name, the docstring and the inputs.

@mcp.tool()
def list_students() -> str:
    """List the names of all students."""
    return ", ".join(name.title() for name in MARKS)


@mcp.tool()
def get_marks(name: str) -> str:
    """Get the list of marks of ONE student."""
    return str(MARKS.get(name.strip().lower(), f"no student called {name}"))


@mcp.tool()
def calculator(expression: str) -> str:
    """Solve a maths expression. Only numbers and + - * / ( ) allowed, like (10+20)/2."""
    if not re.fullmatch(r"[\d\s.+\-*/()]+", expression) or "**" in expression:
        return "error: only numbers and + - * / ( ) are allowed"
    try:
        return str(round(eval(expression), 2))
    except Exception as e:
        return f"error: {e}"


@mcp.tool()
def save_note(text: str) -> str:
    """Save text in the notes file. Use ONLY when the user asks to save or note something."""
    with open(NOTES, "a", encoding="utf-8") as f:
        f.write(text + "\n")
    return f"saved to {NOTES.name}"


if __name__ == "__main__":
    mcp.run()
