## Hint 1

Each tool needs three things: a `name`, a `description` and an `input_schema`. The schema works like `RECORD_QUESTION` in Stage 1: one property, a string, listed in `required`.

Write each description as advice to Claude about when to pick the tool. Claude reads it to choose.

## Hint 2

The schema for `run_sql`:

```python
"input_schema": {
    "type": "object",
    "properties": {
        "sql": {"type": "string", "description": "One Snowflake SELECT statement with fully qualified table names."},
    },
    "required": ["sql"],
},
```

The call is the Stage 1 call with `tools=TOOLS` and `tool_choice={"type": "any"}`. With `any`, Claude must call a tool but chooses which one. The reply has a `tool_use` block with a `.name` and an `.input`.

## Hint 3

The full file below `import os`:

```python
TOOLS = [
    {
        "name": "run_sql",
        "description": (
            "Run one read-only SELECT query on Snowflake and get back the column names and up to 50 rows. "
            "Use it to answer questions about the data. Always use fully qualified table names, "
            "such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "One Snowflake SELECT statement with fully qualified table names."},
            },
            "required": ["sql"],
        },
    },
    {
        "name": "describe_table",
        "description": (
            "Get the column names and types of one Snowflake table. "
            "Use it before writing SQL when you do not know the columns."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "description": "A fully qualified table name, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."},
            },
            "required": ["table"],
        },
    },
]


def pick_tool(client, question: str) -> dict:
    reply = client.messages.create(
        model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
        max_tokens=512,
        tools=TOOLS,
        tool_choice={"type": "any"},
        messages=[{"role": "user", "content": question}],
    )
    block = next(b for b in reply.content if b.type == "tool_use")
    return {"name": block.name, "input": block.input}
```

If the live check picks `run_sql` for a question about columns, make the `describe_table` description clearer about columns and types.
