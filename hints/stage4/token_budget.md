## Hint 1

Start from your `tool_errors` solution.

- In `run_tool`, the `run_sql` branch calls `check_sql(tool_input["sql"])` first and returns an error result when the query is blocked. Nothing else in `run_tool` changes.
- In `run_agent`, keep a `tokens = 0` before the loop and add each reply's `usage` to it right after the call. Every return includes `"tokens": tokens`.

## Hint 2

The order of the checks after each call matters:

```python
tokens += reply.usage.input_tokens + reply.usage.output_tokens
if reply.stop_reason != "tool_use":
    return {...,  "stop": reply.stop_reason, "tokens": tokens}
if tokens > max_total_tokens:
    return {..., "stop": "budget", "tokens": tokens}
# only now run the tools
```

The budget check sits before the tools run, so a run that is already over budget does not send one more query to Snowflake. Use `>`: a run that lands exactly on the budget is not over it.

## Hint 3

```python
def run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict:
    try:
        if name == "run_sql":
            allowed, reason = check_sql(tool_input["sql"])
            if not allowed:
                return {"type": "tool_result", "tool_use_id": tool_use_id,
                        "content": f"Query blocked: {reason}", "is_error": True}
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


def run_agent(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    text = ""
    tokens = 0
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        tokens += reply.usage.input_tokens + reply.usage.output_tokens
        text = "".join(b.text for b in reply.content if b.type == "text").strip()
        if reply.stop_reason != "tool_use":
            return {"answer": text, "turns": turn, "stop": reply.stop_reason, "tokens": tokens}
        if tokens > max_total_tokens:
            return {"answer": text, "turns": turn, "stop": "budget", "tokens": tokens}
        results = [run_tool(conn, b.name, b.input, b.id) for b in reply.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return {"answer": text, "turns": max_turns, "stop": "max_turns", "tokens": tokens}
```

If the live answer has no 99 in it, Claude worded it differently. Press `v` again.
