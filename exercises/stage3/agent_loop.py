"""Exercise: loop until Claude is done.

SYSTEM, TOOLS, run_sql and describe_table are ready-made below. You write run_agent().

TASK: write run_agent(client, conn, question, max_turns=8). It returns
{"answer": str, "turns": int, "stop": str}.
1. Start the conversation: messages = [{"role": "user", "content": question}].
2. Up to max_turns times, call client.messages.create(...) with:
   - model: os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside the function
   - max_tokens: 1024
   - system: SYSTEM
   - tools: TOOLS (no tool_choice)
   - messages: messages
3. Append the reply as {"role": "assistant", "content": reply.content}, unchanged.
   It can hold thinking blocks, and the API needs them back next to the tool_use blocks.
4. If reply.stop_reason is "tool_use", run every tool_use block (run_sql or
   describe_table, as in Stage 2), turn each result into
       {"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(result)}
   and append ONE user message holding all of them, in the order of the blocks. Loop again.
5. Any other stop_reason ends the loop. Return:
   - "answer": the reply's text (join the .text of every text block, then strip())
   - "turns": how many times you called Claude
   - "stop": reply.stop_reason ("end_turn" when Claude is done)
6. If you used up max_turns and Claude still wanted a tool, return "stop": "max_turns",
   "turns": max_turns and the last reply's text as "answer".

The live check asks which payment method has the highest total in RAW_PAYMENTS and
expects credit_card in the answer and stop end_turn. A few turns cost well under a
cent. If the answer says "credit card" without the underscore, press v again.

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The
checker passes in fakes first, then real ones. Lesson: lessons/stage3/agent_loop.html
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
    # TODO: call Claude in a loop, run the tools it asks for, stop on any stop_reason other than tool_use
    raise NotImplementedError("Write run_agent(): loop over client.messages.create, run every tool_use block, return answer, turns and stop.")
