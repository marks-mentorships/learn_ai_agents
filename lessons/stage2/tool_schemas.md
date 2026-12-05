# Tools Claude can call

> **Before you start.** This stage queries `LEARN_SNOWFLAKE.RAW.RAW_ORDERS`, so it needs Stage 3 of the Snowflake course done. If you skipped it or your trial was reset, run `uv run snowflake-learn catch-up 3` from the `snowflake` folder. The checker connects with the `[learn]` connection from the Snowflake course, or the one named in `SNOWFLAKE_CONNECTION`.

In Stage 1 you used a tool only for its shape: Claude filled in `record_question` and you kept the input. Now the tools do real work. A tool has two halves:

- **A function in your code**, such as `run_sql(conn, sql)`. It talks to Snowflake.
- **A definition Claude reads**: a name, a description and a JSON schema for the input. Claude never sees your code, only this.

Claude picks a tool and writes its input. Your code runs the function. This lesson builds both halves. The next lesson sends the result back.

![Your code holds run_sql and describe_table, which Claude never sees, while Claude reads only the definition with its name, description and input_schema, picks describe_table in a tool_use block, and your code runs it.](../../images/stage2/tool_schemas/two_halves.png)

## Two Snowflake tools

An analyst agent needs two things: to look at a table's columns, and to run a query. Both are short functions on a DB-API cursor:

```python
def run_sql(conn, sql: str, limit: int = 50) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = [[_json_value(v) for v in row] for row in cur.fetchmany(limit)]
    finally:
        cur.close()
    return {"columns": columns, "rows": rows}
```

Three choices matter here:

- **`fetchmany(limit)`, not `fetchall()`.** Claude writes the SQL, and it may forget a `LIMIT`. Fifty rows is plenty to answer a question and keeps the reply small. Every row you send back is input tokens you pay for.
- **JSON-friendly values.** The result goes back to Claude as JSON text. The Snowflake connector hands back an `int` for a `NUMBER` with no decimals, such as `COUNT(*)`, but a `Decimal` for a `NUMBER` with decimals, such as `NUMBER(10,2)`, and a `date` for a `DATE` column. `json.dumps` accepts the `int` and rejects the other two. `_json_value` keeps `None`, strings, numbers and booleans, and turns anything else into `str(value)`.
- **Close the cursor in `finally`.** A bad query raises, and the cursor still gets closed.

`describe_table` runs `DESCRIBE TABLE`. Snowflake returns one row per column, and the output columns are `name`, `type`, `kind`, `null?`, `default` and several more ([DESCRIBE TABLE](https://docs.snowflake.com/en/sql-reference/sql/desc-table)). You only need `name` and `type`. Find them by name in `cur.description`, not by position, so a new output column cannot break the tool:

```python
cur.execute(f"DESCRIBE TABLE {table}")
names = [d[0].lower() for d in cur.description]
name_at, type_at = names.index("name"), names.index("type")
columns = [{"name": row[name_at], "type": row[type_at]} for row in cur.fetchall()]
```

For `LEARN_SNOWFLAKE.RAW.RAW_ORDERS` it returns:

```python
{"columns": [
    {"name": "ID", "type": "NUMBER(38,0)"},
    {"name": "USER_ID", "type": "NUMBER(38,0)"},
    {"name": "ORDER_DATE", "type": "DATE"},
    {"name": "STATUS", "type": "VARCHAR(16777216)"},
]}
```

## Describe the tools to Claude

The definition looks like `RECORD_QUESTION` from Stage 1:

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
    # describe_table: one required string, "table"
]
```

The description is the most important line. Claude reads it to choose between tools, so write it as advice about *when* to use the tool, not only what it does. "Use it before writing SQL when you do not know the columns" steers a question about columns to `describe_table`. "Always use fully qualified table names" gets you `LEARN_SNOWFLAKE.RAW.RAW_ORDERS` instead of a bare `RAW_ORDERS`, which fails because the `[learn]` connection sets no current database or schema.

## Let Claude pick

`tool_choice` decides how free Claude is ([forcing tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use#forcing-tool-use)):

| `tool_choice` | What Claude does |
|---|---|
| `{"type": "auto"}` | Decides whether to call a tool at all. The default when you send `tools`. |
| `{"type": "any"}` | Must call one of the tools, but picks which one. |
| `{"type": "tool", "name": "run_sql"}` | Must call that one tool. Stage 1 used this. |
| `{"type": "none"}` | Must not call a tool. |

To test your descriptions, use `any`. Claude has to pick a tool, so the only question is which one:

```python
reply = client.messages.create(
    model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
    max_tokens=512,
    tools=TOOLS,
    tool_choice={"type": "any"},
    messages=[{"role": "user", "content": "What columns does LEARN_SNOWFLAKE.RAW.RAW_ORDERS have?"}],
)
block = next(b for b in reply.content if b.type == "tool_use")
block.name   # "describe_table"
block.input  # {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}
```

With `any` or a named tool, the reply starts straight with the `tool_use` block, with no text before it.

Not every model accepts a forced tool. `claude-haiku-5-5`, the course default, does, and a forced call skips its thinking. Claude Opus 5.5, Claude Sonnet 5.5 and the Claude Fable and Claude Mythos 5.1 and 5.2 models reject `any` and a named tool with a 400 error, and so does any model with manual extended thinking (`thinking: {type: "enabled"}`). If you change `AGENT_MODEL`, check the model before you rely on `any`.

## What the checks cost

The `sql_tools` live check calls Snowflake only, so it needs no API key and costs no Anthropic credit. It runs one `COUNT(*)` on the warehouse named in your `[learn]` connection, paid from your trial credits as in the Snowflake course. The `tool_specs` live check makes one call, the same price as a Stage 1 check: well under a cent.

## Common pitfalls

- **A vague description.** "Runs SQL" and "Describes a table" give Claude nothing to choose on. Say when to use each one.
- **`fetchall()` on Claude's SQL.** One `SELECT *` on a large table fills the reply. Pass `limit` to `fetchmany`.
- **Returning raw Snowflake values.** A `Decimal` breaks `json.dumps` in the next lesson. Convert in the tool, where you know the data.
- **Reading `row[0]` and `row[1]` from `DESCRIBE TABLE`.** It works today. Read by column name so it keeps working.
- **Bare table names.** With no current database or schema, `RAW_ORDERS` fails. Ask for `LEARN_SNOWFLAKE.RAW.RAW_ORDERS` in the descriptions.

## Walkthrough

1. Open `exercises/stage2/sql_tools.py`. Write `run_sql` and `describe_table`. Press `v`. The live check runs `run_sql` on your `[learn]` connection.
2. Open `exercises/stage2/tool_specs.py`. Finish `TOOLS`, then write `pick_tool`. Press `v`. The live check asks about columns and expects `describe_table`.
