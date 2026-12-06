"""Exercise: a Snowflake MCP server.

The server object `mcp`, check_sql (the sql_guard solution), prepare (the session_guard
solution, with the query tag 'learn-mcp'), query, describe and list_tool_names are
ready-made below. You write get_conn(), run_sql() and describe_table().

TASK 1: write get_conn(). The first time it is called, open a connection with
    snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn"))
call prepare(conn) on it, keep it in the module variable _conn and return it. Every
later call returns the same _conn. Nothing connects when the server starts: the
connection opens on the first tool call, once per server process.

TASK 2: make run_sql(sql) and describe_table(table) MCP tools: put @mcp.tool() on the
line above each def. The type hints become the input schema and the docstring becomes
the description Claude reads, so keep both.
- run_sql: check the SQL with check_sql(sql). If it is blocked, raise
  ToolError(f"Query blocked: {reason}") and do not touch Snowflake. Otherwise return
  query(get_conn(), sql), the Stage 2 {"columns", "rows"} shape with at most 50 rows.
- describe_table: the table name goes into SQL, so check f"DESCRIBE TABLE {table}" with
  check_sql the same way, then return describe(get_conn(), table).
- If running the query raises (Snowflake says the table does not exist, say), catch it
  and raise ToolError(f"{type(e).__name__}: {e}") from it.
Raise ToolError, not ValueError: MCPServer sends a ToolError's message to the client as
an error result, but for any other exception the client sees only
"Error executing tool run_sql".

The server runs over stdio when you start the file: python exercises/stage5/mcp_server.py.
The live check calls list_tool_names(), which connects to `mcp` in memory and expects
"describe_table, run_sql". It needs no API key and does not touch Snowflake.

Lesson: lessons/stage5/mcp_basics.html
"""

import asyncio
import os
import re

import snowflake.connector
from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

ALLOWED_FIRST_WORDS = {"SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"}
BLOCKED_WORDS = {
    "INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "DROP", "ALTER", "GRANT", "REVOKE",
    "TRUNCATE", "COPY", "PUT", "GET", "CALL", "EXECUTE", "USE", "UNDROP",
}
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
SETTINGS = [
    "USE ROLE LEARN_READER",
    "USE SECONDARY ROLES NONE",
    "USE WAREHOUSE LEARN_WH",
    "ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30",
    "ALTER SESSION SET QUERY_TAG = 'learn-mcp'",
]

mcp = MCPServer("learn-snowflake")
_conn = None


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


def prepare(conn) -> dict:
    cur = conn.cursor()
    try:
        for sql in SETTINGS:
            cur.execute(sql)
        cur.execute("SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()")
        role, warehouse = cur.fetchone()
        cur.execute("SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION")
        names = [d[0].lower() for d in cur.description]
        timeout = int(cur.fetchone()[names.index("value")])
    finally:
        cur.close()
    return {"role": role, "warehouse": warehouse, "timeout": timeout}


def _json_value(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def query(conn, sql: str, limit: int = 50) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = [[_json_value(v) for v in row] for row in cur.fetchmany(limit)]
    finally:
        cur.close()
    return {"columns": columns, "rows": rows}


def describe(conn, table: str) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(f"DESCRIBE TABLE {table}")
        names = [d[0].lower() for d in cur.description]
        name_at, type_at = names.index("name"), names.index("type")
        columns = [{"name": row[name_at], "type": row[type_at]} for row in cur.fetchall()]
    finally:
        cur.close()
    return {"columns": columns}


def get_conn():
    # TODO: open the connection on the first call, prepare it, keep it in _conn; return _conn
    raise NotImplementedError("Write get_conn(): open and prepare one connection, then hand back the same one.")


def run_sql(sql: str) -> dict:
    """Run one read-only SELECT or SHOW query on Snowflake and get back the column names and up to 50 rows.
    Always use fully qualified table names, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."""
    # TODO: register with @mcp.tool(); raise ToolError for blocked SQL and for Snowflake errors
    raise NotImplementedError("Write run_sql(): check the SQL, then return query(get_conn(), sql).")


def describe_table(table: str) -> dict:
    """Get the column names and types of one Snowflake table, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS.
    Use it before writing SQL when you do not know the columns."""
    # TODO: register with @mcp.tool(); check f"DESCRIBE TABLE {table}", then return describe(get_conn(), table)
    raise NotImplementedError("Write describe_table(): check the statement, then return describe(get_conn(), table).")


def list_tool_names() -> str:
    async def names():
        async with Client(mcp) as client:
            listed = await client.list_tools()
            return sorted(tool.name for tool in listed.tools)

    return ", ".join(asyncio.run(names()))


if __name__ == "__main__":
    mcp.run()
