# Errors and recovery

> **Before you start.** This lesson queries `LEARN_SNOWFLAKE.RAW` over the `[learn]` connection. If you did the Snowflake course you already have its tables. Otherwise run `uv run ai-agents-learn setup` once from the course folder.

Claude writes SQL, and some of it will be wrong. It guesses a table name, misspells a column, or leaves out an input. In your `agent_loop` solution any of these raises inside the tool call, the exception climbs out of the loop, and the whole run dies. The user gets a traceback instead of an answer.

An agent should treat a failed tool like a person treats a failed query: read the error, fix the query, try again. For that, Claude has to see the error.

## An error is a result

When a tool fails, send a `tool_result` anyway, with `is_error` set ([handling errors with is_error](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls#handling-errors-with-is_error)):

```python
{
    "type": "tool_result",
    "tool_use_id": "toolu_01A",
    "content": "ProgrammingError: 002003 (42S02): SQL compilation error:\nObject 'LEARN_SNOWFLAKE.RAW.RAW_ORDER' does not exist or not authorized.",
    "is_error": True,
}
```

Three things make this work:

- **Same shape as a success.** The API still needs one `tool_result` per `tool_use`. An error result fills that slot, so the next call does not fail.
- **The type and the message.** `f"{type(e).__name__}: {e}"` gives Claude `ProgrammingError` and the Snowflake text. The docs ask for instructive messages: say what went wrong, not just "failed".
- **`is_error: True`.** Claude knows the content is an error, not data.

## One function for every tool

Put the dispatch and the error handling in one place:

```python
def run_tool(conn, name, tool_input, tool_use_id):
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
        return {"type": "tool_result", "tool_use_id": tool_use_id,
                "content": f"{type(e).__name__}: {e}", "is_error": True}
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}
```

- `tool_input["sql"]` is inside the `try`. If Claude sends `{"query": ...}` instead, the `KeyError: 'sql'` goes back as an error result too.
- `json.dumps` is inside the `try`. A value it cannot encode becomes an error result, not a crash.
- An unknown name lists the real tools, so Claude can pick one of them next turn.

The loop then calls `run_tool(conn, block.name, block.input, block.id)` for every `tool_use` block. Nothing else changes.

## Tell Claude what to do with an error

A result marked as an error is only half of it. The system prompt says what to do next:

> A tool result marked as an error says what went wrong. Read it and try another approach: if a table does not exist, list the tables with SHOW TABLES IN SCHEMA LEARN_SNOWFLAKE.RAW, or check a name with describe_table.

`run_sql`'s description now allows `SHOW` too, so Claude has a way to look around. With both in place, the live question "How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDER?" often goes like this:

| Turn | Claude does | Your result |
|---|---|---|
| 1 | `SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDER` | Error: object does not exist |
| 2 | `SHOW TABLES IN SCHEMA LEARN_SNOWFLAKE.RAW` | `RAW_CUSTOMERS`, `RAW_ORDERS`, `RAW_PAYMENTS`, `ORDER_EVENTS` |
| 3 | `SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS` | 99 |
| 4 | "RAW_ORDER does not exist; RAW_ORDERS has 99 rows." | (`end_turn`) |

![In turn 1 Claude queries RAW_ORDER and gets back a tool_result with is_error true, reads the error, lists the tables with SHOW TABLES in turn 2, counts RAW_ORDERS in turn 3 and gets 99, and answers in turn 4 with stop_reason end_turn.](../../images/stage3/errors_recovery/retry_turns.png)

Claude may also guess `RAW_ORDERS` straight away after the error and finish in three turns. Either way the loop ends on `end_turn` with 99 in the answer.

## Retries cost turns

Claude may call a failing tool again with a new `tool_use` block, and again. The docs say to limit how many retries your loop allows. You already do: `max_turns` caps every call, retries included. If a run ends with `stop: "max_turns"` after a string of errors, the answer is not finished and the caller should know.

## What the check costs

The live check takes 3 to 5 calls. The `SHOW TABLES` result is wide (one row per table with many columns, such as `rows`, `bytes` and `owner`), and every later call resends it. Say 5 calls with 10,000 input tokens between them and 1,500 output tokens, thinking included. At the Claude Haiku 5.5 prices in the course README ($0.10 per million input tokens, $0.50 per million output tokens), that is $0.001 for input plus $0.00075 for output: under $0.002 per live check, or about 500 checks for one dollar. The `SHOW` and `COUNT(*)` queries come from your Snowflake trial credits.

## Common pitfalls

- **Catching the error and re-raising.** The point is to return it. Only `run_tool` catches; the loop never sees an exception from a tool.
- **Skipping the result for a failed tool.** Every `tool_use` needs a `tool_result`, or the next call is rejected.
- **A bare `"failed"` as content.** Claude cannot fix what it cannot see. Send the type and the message.
- **Hiding the error from yourself.** The error goes to Claude, and it stays in `messages`. When a run goes wrong, print the conversation and read the error results.

## Walkthrough

![run_tool turns three tool_use blocks into tool_result blocks: a working run_sql call returns the rows as JSON, a wrong input key returns KeyError 'sql' with is_error true, and the unknown tool list_tables returns a message listing run_sql and describe_table with is_error true.](../../images/stage3/tool_errors/run_tool_paths.png)

1. Open `exercises/stage3/tool_errors.py`. `SYSTEM`, `TOOLS`, `run_sql` and `describe_table` are ready-made.
2. Write `run_tool`, then `run_agent` using it. Press `v`.
3. The live check asks about `RAW_ORDER`, a table that does not exist, and expects `stop` equal to `end_turn` and `99` in the answer. If the answer has no 99 in it, Claude took a different path through the errors: press `v` again.
