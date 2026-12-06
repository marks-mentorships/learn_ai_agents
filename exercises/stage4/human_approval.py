"""Exercise: ask before running a query.

SYSTEM, TOOLS, run_sql, describe_table and run_tool (the tool_errors solution) are
ready-made below. You write run_agent().

TASK: write run_agent(client, conn, question, approve, max_turns=8), the loop from
tool_errors.py: model os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
max_tokens=1024, system=SYSTEM, tools=TOOLS; append each reply.content unchanged; one
tool_result for every tool_use block, all in one user message, in the order of the
blocks. Return {"answer": str, "turns": int, "stop": str}: the last reply's text, the
number of calls, and stop_reason (or "max_turns").

The change: `approve` is a function approve(sql: str) -> bool that asks a person.
Before every run_sql, call approve(block.input.get("sql", "")).
- True: run the tool with run_tool as usual.
- False: do not run it. The result is exactly
      {"type": "tool_result", "tool_use_id": block.id,
       "content": "The user did not approve this query.", "is_error": True}
  and the loop goes on, so Claude can tell the user what it wanted to run.
describe_table only reads a table's columns and needs no approval.

There is no live check: the approval comes from a person, and the checker cannot
press a key for you. In a terminal you could pass
    approve=lambda sql: input(f"Run {sql}? [y/N] ").strip().lower() == "y"

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The
checker passes in fakes. Lesson: lessons/stage4/budgets_approval.html
"""

import json
import os

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "Call describe_table when you do not know a table's columns, then query it with run_sql. "
    "A person approves every run_sql query before it runs. If a query is not approved, do not send it again: "
    "say which query you wanted to run and why. "
    "Answer in one short sentence that includes the numbers you found."
)

TOOLS = [
    {
        "name": "run_sql",
        "description": (
            "Run one read-only SELECT or SHOW query on Snowflake and get back the column names and up to 50 rows. "
            "A person approves each query before it runs. "
            "Always use fully qualified table names, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "One Snowflake SELECT or SHOW statement with fully qualified table names."},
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


def _json_value(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def run_sql(conn, sql: str, limit: int = 50) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = [[_json_value(v) for v in row] for row in cur.fetchmany(limit)]
    finally:
        cur.close()
    return {"columns": columns, "rows": rows}


def describe_table(conn, table: str) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(f"DESCRIBE TABLE {table}")
        names = [d[0].lower() for d in cur.description]
        name_at, type_at = names.index("name"), names.index("type")
        columns = [{"name": row[name_at], "type": row[type_at]} for row in cur.fetchall()]
    finally:
        cur.close()
    return {"columns": columns}


def run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict:
    try:
        if name == "run_sql":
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


def run_agent(client, conn, question: str, approve, max_turns: int = 8) -> dict:
    # TODO: the agent loop, calling approve(sql) before every run_sql and sending a denial back as an error result
    raise NotImplementedError("Write run_agent(): the agent loop with approve() before every run_sql.")
