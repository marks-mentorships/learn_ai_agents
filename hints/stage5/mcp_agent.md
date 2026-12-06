## Hint 1

Start from your Stage 3 `agent_loop` solution. Three things change:

- The tools come from the server: list them once at the start and convert each with `to_anthropic_tool`.
- `run_tool` is `async` and calls `session.call_tool` instead of a Python function, so the loop must `await` it.
- Everything happens inside one `async with open_session(...) as session:` block, in an `async def` that `run_agent` runs with `asyncio.run()`.

## Hint 2

```python
def run_agent(client, question, server_command=None, max_turns=8):
    async def main():
        async with open_session(server_command or DEFAULT_SERVER) as session:
            listed = await session.list_tools()
            tools = [to_anthropic_tool(t) for t in listed.tools]
            # the Stage 3 loop, with tools=tools and
            # results = [await run_tool(session, b.name, b.input, b.id) for b in ... if b.type == "tool_use"]
            ...

    return asyncio.run(main())
```

In `run_tool`, build the block first, then add `block["is_error"] = True` only when `result.is_error` is True.

## Hint 3

```python
def to_anthropic_tool(tool) -> dict:
    return {"name": tool.name, "description": tool.description or "", "input_schema": tool.input_schema}


async def run_tool(session, name: str, tool_input: dict, tool_use_id: str) -> dict:
    result = await session.call_tool(name, tool_input)
    text = "\n".join(block.text for block in result.content if block.type == "text")
    block = {"type": "tool_result", "tool_use_id": tool_use_id, "content": text}
    if result.is_error:
        block["is_error"] = True
    return block


def run_agent(client, question: str, server_command: list[str] | None = None, max_turns: int = 8) -> dict:
    async def main():
        async with open_session(server_command or DEFAULT_SERVER) as session:
            listed = await session.list_tools()
            tools = [to_anthropic_tool(tool) for tool in listed.tools]
            model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
            messages = [{"role": "user", "content": question}]
            text = ""
            for turn in range(1, max_turns + 1):
                reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=tools, messages=messages)
                messages.append({"role": "assistant", "content": reply.content})
                text = "".join(b.text for b in reply.content if b.type == "text").strip()
                if reply.stop_reason != "tool_use":
                    return {"answer": text, "turns": turn, "stop": reply.stop_reason}
                results = [await run_tool(session, b.name, b.input, b.id) for b in reply.content if b.type == "tool_use"]
                messages.append({"role": "user", "content": results})
            return {"answer": text, "turns": max_turns, "stop": "max_turns"}

    return asyncio.run(main())
```

If the live answer has no 99 in it, Claude worded it differently. Press `v` again.
