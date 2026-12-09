## Hint 1

Two functions, and the second one is your Stage 4 loop with three additions.

`schema_context(conn)`:

1. Open a cursor, run the `INFORMATION_SCHEMA.COLUMNS` query from the task, `fetchall()`, close the cursor.
2. Group the rows by table, keeping the order they come in. A dict of lists does that: `columns.setdefault(table, []).append(...)`.
3. One line per table: `RAW_ORDERS: ID NUMBER, USER_ID NUMBER, ...`, joined with newlines.

`answer(...)`: start from your `run_tool` and `run_agent` in `exercises/stage4/token_budget.py`. The additions:

- `prepare(conn)` first, then the system prompt: `SYSTEM`, a sentence that amounts are in cents, and `schema_context(conn)`.
- A `statements` list. Add every `run_sql` statement of a reply when you run that reply's tools, before the tools run, so a blocked one is in the list too.
- `"sql": statements` in every return.

## Hint 2

The order inside one turn matters:

```python
reply = client.messages.create(model=model, max_tokens=1024, system=system, tools=TOOLS, messages=messages)
messages.append({"role": "assistant", "content": reply.content})
tokens += reply.usage.input_tokens + reply.usage.output_tokens
if reply.stop_reason != "tool_use":      # Claude answered: stop_reason first
    return {..., "stop": reply.stop_reason}
if tokens > max_total_tokens:            # then the budget, before any tool runs
    return {..., "stop": "budget"}
uses = [block for block in reply.content if block.type == "tool_use"]
statements += [block.input["sql"] for block in uses if block.name == "run_sql" and "sql" in block.input]
messages.append({"role": "user", "content": [run_tool(conn, block.name, block.input, block.id) for block in uses]})
```

The system prompt is built once, before the loop, and the same string goes in every call. `run_tool` is the Stage 4 one: `check_sql` before `run_sql`, a blocked query is `{"is_error": True}`, an exception is an error result.

## Hint 3

```python
def schema_context(conn) -> str:
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE FROM LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = 'RAW' ORDER BY TABLE_NAME, ORDINAL_POSITION"
        )
        rows = cur.fetchall()
    finally:
        cur.close()
    columns = {}
    for table, column, data_type in rows:
        columns.setdefault(table, []).append(f"{column} {data_type}")
    return "\n".join(f"{table}: {', '.join(parts)}" for table, parts in columns.items())


def run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict:
    try:
        if name == "run_sql":
            allowed, reason = check_sql(tool_input["sql"])
            if not allowed:
                return {"type": "tool_result", "tool_use_id": tool_use_id, "content": f"Query blocked: {reason}", "is_error": True}
            content = json.dumps(run_sql(conn, tool_input["sql"]))
        elif name == "describe_table":
            content = json.dumps(describe_table(conn, tool_input["table"]))
        else:
            available = ", ".join(tool["name"] for tool in TOOLS)
            return {
                "type": "tool_result",
                "tool_use_id": tool_use_id,
                "content": f"Unknown tool {name!r}. Available tools: {available}.",
                "is_error": True,
            }
    except Exception as e:
        return {"type": "tool_result", "tool_use_id": tool_use_id, "content": f"{type(e).__name__}: {e}", "is_error": True}
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}


def answer(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict:
    prepare(conn)
    system = (
        f"{SYSTEM}\n\n"
        "Every amount column is in cents: divide by 100 to report dollars.\n\n"
        f"Tables in LEARN_SNOWFLAKE.RAW, one per line with column and type:\n{schema_context(conn)}"
    )
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    statements = []
    reply = None
    tokens = 0
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=system, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        tokens += reply.usage.input_tokens + reply.usage.output_tokens
        if reply.stop_reason != "tool_use":
            return {"answer": _text(reply), "sql": statements, "turns": turn, "stop": reply.stop_reason, "tokens": tokens}
        if tokens > max_total_tokens:
            return {"answer": _text(reply), "sql": statements, "turns": turn, "stop": "budget", "tokens": tokens}
        uses = [block for block in reply.content if block.type == "tool_use"]
        statements += [block.input["sql"] for block in uses if block.name == "run_sql" and "sql" in block.input]
        messages.append({"role": "user", "content": [run_tool(conn, block.name, block.input, block.id) for block in uses]})
    return {"answer": _text(reply) if reply else "", "sql": statements, "turns": max_turns, "stop": "max_turns", "tokens": tokens}
```

The live check asks for the credit card total in dollars and expects `871` in the answer and `end_turn`. The table holds 87100 cents, and the sentence about cents in the system prompt is what should turn it into 871. The live check only looks for `871` in the answer, so `87100` would pass it too: the fixed check is what requires the sentence about cents, and you should run the file (`uv run python -m exercises.stage8.analyst_agent`) and read the answer yourself. If the answer words it differently, press `v` again.
