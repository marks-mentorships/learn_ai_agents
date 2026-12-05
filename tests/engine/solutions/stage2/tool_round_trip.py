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


def _text(reply) -> str:
    return "".join(block.text for block in reply.content if block.type == "text").strip()


def _run_tool(conn, block) -> dict:
    if block.name == "run_sql":
        return run_sql(conn, block.input["sql"])
    if block.name == "describe_table":
        return describe_table(conn, block.input["table"])
    return {"error": f"unknown tool {block.name}"}


def answer(client, conn, question: str) -> str:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    question_message = {"role": "user", "content": question}
    reply = client.messages.create(
        model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=[question_message]
    )
    if reply.stop_reason != "tool_use":
        return _text(reply)
    results = [
        {"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(_run_tool(conn, block))}
        for block in reply.content
        if block.type == "tool_use"
    ]
    final = client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM,
        tools=TOOLS,
        messages=[
            question_message,
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": results},
        ],
    )
    return _text(final)
