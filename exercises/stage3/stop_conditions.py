"""Exercise: know why the loop stopped.

SYSTEM, TOOLS, run_sql and describe_table are ready-made below. You write run_agent().

TASK: write run_agent(client, conn, question, max_turns=8), the same loop as
agent_loop.py, returning {"answer": str, "turns": int, "stop": str}. This time the
point is "stop": the caller needs to know why the loop ended.

Call client.messages.create with model os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
max_tokens=1024, system=SYSTEM, tools=TOOLS and the messages so far. Append every reply
as {"role": "assistant", "content": reply.content}, unchanged. "turns" counts the calls.

After each reply, look at reply.stop_reason:
- "tool_use": run every tool_use block, append one user message with all the
  tool_result blocks, and loop again. This is the only reason to keep going.
- "end_turn": Claude is done. Return the reply's text, "stop": "end_turn".
- "max_tokens": the reply was cut off. Return its text so far, "stop": "max_tokens".
  Do not run a tool_use block from a cut-off reply: its input may be incomplete.
- anything else: return the reply's text and stop_reason as "stop".
If max_turns calls go by and Claude still wants a tool, return "stop": "max_turns".
The answer is then the last text Claude wrote in any reply (a reply can hold text
and tool_use blocks together), or "" if it never wrote any.

The text of a reply: join the .text of every text block, then strip().

There is no live check for this exercise: the fixed tests cover every stop reason.
Lesson: lessons/stage3/agent_loop.html
"""

import json
import os

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "Call describe_table when you do not know a table's columns, then query it with run_sql. "
    "Keep calling tools until you have the numbers you need. "
    "Write values exactly as they are stored in the data. "
    "Answer in one short sentence that includes the numbers you found."
)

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


def run_agent(client, conn, question: str, max_turns: int = 8) -> dict:
    # TODO: the agent loop, returning "stop" as end_turn, max_tokens, max_turns or the stop_reason
    raise NotImplementedError("Write run_agent(): loop until stop_reason is not tool_use or max_turns runs out, and say why it stopped.")
