## Hint 1

`run_tool` has three outcomes, and all three return a `tool_result` block:

1. The tool worked: `content` is `json.dumps(result)`.
2. The tool raised: `content` is the exception type and message, and `is_error` is `True`.
3. The name is not a tool you have: an error result that names it and lists `run_sql` and `describe_table`.

Then `run_agent` is your `agent_loop` loop, with `run_tool(conn, block.name, block.input, block.id)` for each `tool_use` block.

## Hint 2

Wrap the call in `try`/`except Exception`, and keep `json.dumps` inside the `try` too:

```python
try:
    if name == "run_sql":
        content = json.dumps(run_sql(conn, tool_input["sql"]))
    elif name == "describe_table":
        content = json.dumps(describe_table(conn, tool_input["table"]))
    else:
        ...  # unknown tool
except Exception as e:
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": f"{type(e).__name__}: {e}", "is_error": True}
```

`tool_input["sql"]` raises `KeyError` if Claude left the key out, so it belongs inside the `try` as well.

## Hint 3

```python
def run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict:
    try:
        if name == "run_sql":
            content = json.dumps(run_sql(conn, tool_input["sql"]))
        elif name == "describe_table":
            content = json.dumps(describe_table(conn, tool_input["table"]))
        else:
            available = ", ".join(tool["name"] for tool in TOOLS)
            return {"type": "tool_result", "tool_use_id": tool_use_id,
                    "content": f"Unknown tool {name!r}. Available tools: {available}.", "is_error": True}
    except Exception as e:
        return {"type": "tool_result", "tool_use_id": tool_use_id, "content": f"{type(e).__name__}: {e}", "is_error": True}
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}


def run_agent(client, conn, question: str, max_turns: int = 8) -> dict:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    text = ""
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        text = "".join(b.text for b in reply.content if b.type == "text").strip()
        if reply.stop_reason != "tool_use":
            return {"answer": text, "turns": turn, "stop": reply.stop_reason}
        results = [run_tool(conn, b.name, b.input, b.id) for b in reply.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return {"answer": text, "turns": max_turns, "stop": "max_turns"}
```

If the live answer has no 99 in it, Claude took a different path through the errors. Press `v` again.
