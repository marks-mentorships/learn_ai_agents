## Hint 1

Write the async part first, as `async def _call_tool(command, name, arguments)`, then make `call_tool` one line: `return asyncio.run(_call_tool(command, name, arguments))`. Do the same for `list_tools`.

The text of a result is in `result.content`, a list of blocks. Keep the blocks whose `.type` is `"text"` and join their `.text`.

## Hint 2

```python
params = StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ))
async with stdio_client(params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        result = await session.call_tool(name, arguments)
```

The flag is `result.is_error` in Python. `result.isError` does not exist on the Python object; that is the JSON name. Wrap it in `bool(...)` so the dict holds a plain `True` or `False`.

## Hint 3

```python
def _params(command: list[str]) -> StdioServerParameters:
    return StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ))


async def _call_tool(command: list[str], name: str, arguments: dict) -> dict:
    async with stdio_client(_params(command)) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
    text = "\n".join(block.text for block in result.content if block.type == "text")
    return {"is_error": bool(result.is_error), "text": text}


async def _list_tools(command: list[str]) -> list[str]:
    async with stdio_client(_params(command)) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
    return [tool.name for tool in listed.tools]


def call_tool(command: list[str], name: str, arguments: dict) -> dict:
    return asyncio.run(_call_tool(command, name, arguments))


def list_tools(command: list[str]) -> list[str]:
    return asyncio.run(_list_tools(command))
```

If the live check reports a Snowflake error in the text, the client worked: it is your server that could not connect or query. Finish `mcp_server` and check that `[learn]` connects.
