# Lab 19 Notes: MCP

## What is MCP?

In Lab 18 we wrote tools like `get_marks` and `calculator` inside the agent file. They worked, but only that one agent could use them. To use the same tools in another app, we would have to write them again.

MCP (Model Context Protocol) solves this. It is a common way for AI apps and tools to talk to each other. It is like USB: a keyboard works with any laptop because both follow the same standard.

Two words to remember:

- **Server**: the program that has the tools. Ours is `Lab19_mcp_server.py`.
- **Client**: the side that connects and uses the tools. In class we used two clients, our own agent and Claude Desktop.

The server has no AI in it. It is normal Python. The LLM only decides which tool to call.

## How we made the server

Three things:

1. Create it: `mcp = MCPServer("cohort4-marks")`
2. Put `@mcp.tool()` above each function
3. Start it: `mcp.run()`

Write a clear docstring and type hints for every tool. The LLM never sees your code. It only sees the name, the docstring and the inputs, and picks a tool from that.

Do not use `print()` in the server. The server and client send messages to each other through the same output that `print()` uses, so it can break the connection.

## Using it with our agent

```
pip install "mcp>=2" requests
python Lab19_mcp_agent.py
```

Ollama must be running with `qwen3:4b`. You don't need to start the server separately, the agent starts it.

The loop is the same as Lab 18. The difference is that the agent asks the server for its list of tools, so we don't type that list in the agent.

## Using it with Claude Desktop

**1. Get the path of your Python**

```
python -c "import sys; print(sys.executable)"
```

Also copy the full path of `Lab19_mcp_server.py` (in VS Code: right click the file, Copy Path).

**2. Open the config file**

In Claude Desktop go to Settings > Developer > Edit Config. Open `claude_desktop_config.json` in VS Code.

**3. Add the server**

Put your own two paths here:

```json
{
  "mcpServers": {
    "cohort4-marks": {
      "command": "C:\\path\\to\\python.exe",
      "args": ["C:\\path\\to\\Lab19_mcp_server.py"]
    }
  }
}
```

Use double backslashes `\\` in the paths. If the file already has something in it, don't delete it. Add `"mcpServers"` next to what is there, with a comma in between.

**4. Restart Claude Desktop**

Quit it fully from the system tray (near the clock) and open it again. Closing the window is not enough. `cohort4-marks` should now appear under Settings > Developer.

**5. Ask something**

- Use cohort4-marks to find who has the highest average.
- Find Rahul's average and save it in my notes.

Claude will ask for permission before it runs a tool. After the second question, open `Lab19_notes.txt` and check that the note is there.

## Common errors

**No module named 'mcp'** or **No module named 'mcp.server.mcpserver'**
You have an old version, or `mcp` is installed in a different Python. This happens a lot when you install with `pip` but run with `py`. Install it using the same Python you run with:

```
python -m pip install -U "mcp>=2"
```

In Claude Desktop, also check that `command` points to this same Python.

**cannot import FastMCP**
Many tutorials online use `FastMCP`. That is the old name. In version 2 it is `MCPServer`.

**Server is not showing in Claude Desktop**
Check that you saved the config file and fully quit the app. Then check the JSON for a missing comma or a single `\`.

## Be careful

An MCP server runs on your laptop and can do whatever its code does, including reading and changing files. Don't add a server from the internet unless you trust it.

## Practice

1. Add a tool `today()` to the server that returns today's date. Run the agent without changing it. Can it use the new tool?
2. Change the docstring of `get_marks` to "Does something." and ask for Priya's marks. What happens, and why?
3. Make the `retrieve()` function from Lab 17 an MCP tool, then ask Claude Desktop a question about the course handbook.

## Check yourself

- What is the difference between an MCP server and an MCP client?
- Who decides which tool to call? Who actually runs it?
- Why is MCP better than writing the tools inside the agent?
