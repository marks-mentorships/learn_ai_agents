"""Exercise: stop at a token budget.

SYSTEM, TOOLS, run_sql, describe_table and check_sql (the sql_guard solution) are
ready-made below. You write run_tool() and run_agent().

TASK 1: write run_tool(conn, name, tool_input, tool_use_id) -> dict, the one from
tool_errors.py with one change: for "run_sql", call check_sql(tool_input["sql"]) first.
If it is blocked, do not run it; return
    {"type": "tool_result", "tool_use_id": tool_use_id,
     "content": f"Query blocked: {reason}", "is_error": True}
Everything else is as before: json.dumps(result) on success, f"{type(e).__name__}: {e}"
with "is_error": True when a tool raises, and an error that lists the tools for an
unknown name.

TASK 2: write run_agent(client, conn, question, max_turns=8, max_total_tokens=20000),
the loop from tool_errors.py with a token budget: model
os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), max_tokens=1024, system=SYSTEM,
tools=TOOLS; append each reply.content unchanged; run_tool for every tool_use block,
all results in one user message. After every call, add
reply.usage.input_tokens + reply.usage.output_tokens to a running total. Then:
- stop_reason is not "tool_use": return with stop set to the stop_reason
- the total is over max_total_tokens: return with stop "budget", before you run that
  reply's tools
- otherwise run the tools and loop; after max_turns calls, stop is "max_turns"
Return {"answer": str, "turns": int, "stop": str, "tokens": int}: the last reply's
text, the number of calls, why the loop stopped, and the total tokens.

The live check asks how many rows are in RAW_ORDERS and expects 99 in the answer and
stop end_turn. If the answer has no 99 in it, Claude worded it differently; press v
again.

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The
checker passes in fakes first, then real ones. Lesson: lessons/stage4/budgets_approval.html
"""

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


def run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict:
    # TODO: run_tool from tool_errors.py, with check_sql before run_sql
    raise NotImplementedError("Write run_tool(): check run_sql queries with check_sql, and return a tool_result block.")


def run_agent(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict:
    # TODO: the agent loop, adding up reply.usage tokens and stopping with "budget" when the total is over max_total_tokens
    raise NotImplementedError("Write run_agent(): the agent loop with a token budget.")
