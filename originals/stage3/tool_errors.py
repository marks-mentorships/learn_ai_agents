"""Exercise: turn tool errors into results.

SYSTEM, TOOLS, run_sql and describe_table are ready-made below. You write run_tool()
and run_agent().

TASK 1: write run_tool(conn, name, tool_input, tool_use_id) -> dict. It runs one tool
and always returns a tool_result block, never raises:
- name "run_sql": run_sql(conn, tool_input["sql"]); "describe_table":
  describe_table(conn, tool_input["table"]). On success return
      {"type": "tool_result", "tool_use_id": tool_use_id, "content": json.dumps(result)}
- If anything raises (a missing table, a missing input key), return
      {"type": "tool_result", "tool_use_id": tool_use_id,
       "content": f"{type(e).__name__}: {e}", "is_error": True}
- An unknown name is an error result too: "is_error": True, with content that names
  the tool and lists the available tools (the names in TOOLS).

TASK 2: write run_agent(client, conn, question, max_turns=8), the loop from
agent_loop.py: model os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), max_tokens=1024,
system=SYSTEM, tools=TOOLS; append each reply.content unchanged; on "tool_use" call
run_tool(conn, block.name, block.input, block.id) for every tool_use block and send all
the results in one user message. Return {"answer": str, "turns": int, "stop": str}:
the last reply's text, the number of calls, and stop_reason (or "max_turns").

The live check asks about RAW_ORDER, a table that does not exist. Claude gets the error
back, finds RAW_ORDERS and answers 99. If the answer has no 99 in it, Claude took a
different path; press v again.

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The
checker passes in fakes first, then real ones. Lesson: lessons/stage3/errors_recovery.html
"""

import json
import os

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "Call describe_table when you do not know a table's columns, then query it with run_sql. "
    "A tool result marked as an error says what went wrong. Read it and try another approach: "
    "if a table does not exist, list the tables with SHOW TABLES IN SCHEMA LEARN_SNOWFLAKE.RAW, "
    "or check a name with describe_table. "
    "Answer in one short sentence that includes the numbers you found."
)

TOOLS = [
    {
        "name": "run_sql",
        "description": (
            "Run one read-only SELECT or SHOW query on Snowflake and get back the column names and up to 50 rows. "
            "Use it to answer questions about the data, or SHOW TABLES IN SCHEMA LEARN_SNOWFLAKE.RAW to list the tables. "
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
    # TODO: run the named tool and return a tool_result block; turn any exception into one with is_error True
    raise NotImplementedError("Write run_tool(): return a tool_result block, with is_error True when the tool fails or is unknown.")


def run_agent(client, conn, question: str, max_turns: int = 8) -> dict:
    # TODO: the agent loop from agent_loop.py, using run_tool for every tool_use block
    raise NotImplementedError("Write run_agent(): the agent loop, with run_tool for every tool_use block.")
