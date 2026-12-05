"""Exercise: one tool round trip.

SYSTEM, TOOLS, run_sql and describe_table are ready-made below. You write answer().

TASK: write answer(client, conn, question).
1. First call to client.messages.create(...):
   - model: os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside the function
   - max_tokens: 1024
   - system: SYSTEM
   - tools: TOOLS (no tool_choice: Claude decides, which is the default "auto")
   - messages: [{"role": "user", "content": question}]
2. If the reply's stop_reason is not "tool_use", return its text and stop.
3. Otherwise run every tool_use block in reply.content:
   - name "run_sql": run_sql(conn, block.input["sql"])
   - name "describe_table": describe_table(conn, block.input["table"])
   Turn each result into a tool_result block:
       {"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(result)}
4. Second call, same model, max_tokens, system and tools, with three messages:
   - the question as before
   - {"role": "assistant", "content": reply.content}  (the first reply, unchanged)
   - {"role": "user", "content": [all the tool_result blocks]}  (one message)
5. Return the text of the second reply: join the .text of every text block, then strip().

One round trip only: never make a third call. If the live check answer has no 99
in it, Claude probably spent its one round trip on describe_table. Press v again.

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The
checker passes in fakes first, then real ones. Lesson: lessons/stage2/tool_use_cycle.html
"""

import json
import os

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "If the question names a table and needs no column names, query it with run_sql straight away. "
    "Do not call describe_table just to count rows. "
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


def answer(client, conn, question: str) -> str:
    # TODO: call Claude with TOOLS, run the tool_use blocks, send the results back, return the final text
    raise NotImplementedError("Write answer(): call Claude with TOOLS, run each tool_use block, send the tool_result blocks back, return the final text.")
