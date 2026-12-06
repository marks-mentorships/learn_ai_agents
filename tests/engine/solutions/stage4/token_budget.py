import json
import os
import re

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "Call describe_table when you do not know a table's columns, then query it with run_sql. "
    "Only read-only queries run: one SELECT, WITH, SHOW, DESCRIBE or EXPLAIN statement at a time. "
    "A tool result marked as an error says what went wrong. Read it and try another approach. "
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

ALLOWED_FIRST_WORDS = {"SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"}
BLOCKED_WORDS = {
    "INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "DROP", "ALTER", "GRANT", "REVOKE",
    "TRUNCATE", "COPY", "PUT", "GET", "CALL", "EXECUTE", "USE", "UNDROP",
}
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")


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


def _strip(sql: str) -> str | None:
    out, i, n = [], 0, len(sql)
    while i < n:
        two = sql[i:i + 2]
        if two in ("--", "//"):
            end = sql.find("\n", i)
            i = n if end == -1 else end
            out.append(" ")
        elif two == "/*":
            end = sql.find("*/", i + 2)
            if end == -1:
                return None
            i = end + 2
            out.append(" ")
        elif two == "$$" and not (i and (sql[i - 1].isalnum() or sql[i - 1] in "_$")):
            end = sql.find("$$", i + 2)
            if end == -1:
                return None
            i = end + 2
            out.append(" ")
        elif sql[i] in "'\"":
            quote, i = sql[i], i + 1
            while True:
                if i >= n:
                    return None
                if quote == "'" and sql[i] == "\\":
                    i += 2
                elif sql[i] == quote and sql[i + 1:i + 2] == quote:
                    i += 2
                elif sql[i] == quote:
                    i += 1
                    break
                else:
                    i += 1
            out.append(" ")
        else:
            out.append(sql[i])
            i += 1
    return "".join(out)


def check_sql(sql: str) -> tuple[bool, str]:
    text = _strip(sql)
    if text is None:
        return False, "unterminated string, quoted name or comment: every ', \", $$ and /* must be closed"
    if not text.strip():
        return False, "empty: there is no SQL statement to run"
    if "->>" in text:
        return False, "only one statement is allowed: the pipe operator ->> runs another statement"
    parts = text.split(";")
    if not parts[-1].strip():
        parts.pop()
    if len(parts) != 1 or not parts[0].strip():
        return False, "only one statement is allowed, with at most one trailing ;"
    statement = parts[0]
    first = WORD.match(statement.lstrip())
    first_word = first.group(0).upper() if first else statement.split()[0]
    if first_word not in ALLOWED_FIRST_WORDS:
        return False, f"first word {first_word} is not allowed: start with one of {', '.join(sorted(ALLOWED_FIRST_WORDS))}"
    for word in WORD.findall(statement):
        if word.upper() in BLOCKED_WORDS:
            return False, f"blocked word {word.upper()}: this guard only lets read-only queries through"
    return True, "ok"


def _text(reply) -> str:
    return "".join(block.text for block in reply.content if block.type == "text").strip()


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


def run_agent(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    reply = None
    tokens = 0
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        tokens += reply.usage.input_tokens + reply.usage.output_tokens
        if reply.stop_reason != "tool_use":
            return {"answer": _text(reply), "turns": turn, "stop": reply.stop_reason, "tokens": tokens}
        if tokens > max_total_tokens:
            return {"answer": _text(reply), "turns": turn, "stop": "budget", "tokens": tokens}
        results = [run_tool(conn, block.name, block.input, block.id) for block in reply.content if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return {"answer": _text(reply) if reply else "", "turns": max_turns, "stop": "max_turns", "tokens": tokens}
