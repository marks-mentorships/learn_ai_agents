"""Exercise: the data analyst agent.

SYSTEM, TOOLS, run_sql, describe_table, check_sql (the sql_guard solution), prepare (the
session_guard solution) and a main block that asks questions from the terminal are below.
You write schema_context() and answer().

TASK 1: write schema_context(conn) -> str, the map of LEARN_SNOWFLAKE.RAW that goes into the
system prompt. Read it from LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS:
    SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE FROM LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = 'RAW' ORDER BY TABLE_NAME, ORDINAL_POSITION
Return one line per table, tables in the order the rows come back, each line the table
name, a colon, then its columns in order with their types, for example
    RAW_ORDERS: ID NUMBER, USER_ID NUMBER, ORDER_DATE DATE, STATUS TEXT
Join the lines with a newline. Select the three columns in that order.

TASK 2: write answer(client, conn, question, max_turns=8, max_total_tokens=20000) -> dict.
It is your Stage 4 loop (tool_errors + token_budget) with a map of the data:
- call prepare(conn) once, before anything else, so every query runs as LEARN_READER
- build the system prompt once: SYSTEM, then schema_context(conn), and a sentence that
  every amount column is in cents (the real data stores 1000 for $10.00)
- model os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), max_tokens=1024, tools=TOOLS
- run every tool_use block like Stage 4's run_tool: run_sql goes through check_sql first and
  a blocked query becomes a tool_result with "is_error": True, a tool that raises is an
  error tool_result, an unknown tool is an error tool_result. All results of one turn go
  in one user message.
- stop values as in Stage 4: the stop_reason when it is not "tool_use"; "budget" when the
  token total is over max_total_tokens (before that reply's tools run); "max_turns" after
  max_turns calls.
Return {"answer": str, "sql": list[str], "turns": int, "stop": str, "tokens": int}.
"sql" lists every run_sql statement the agent ran, in order, including the ones the guard
blocked. A statement from a reply that stopped on the budget did not run, so it is not
listed. describe_table calls are not listed.

The live check asks for the credit card total in dollars and expects 871 in the answer and
stop end_turn. It only looks for 871, so an answer of 87100 would pass too: the fixed
check is what requires your system prompt to say amounts are in cents, so run the file
yourself (below) and read the answer. If the answer has no 871 in it, Claude worded it
differently; press v again.

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The checker
passes in fakes first, then real ones. You can also run it yourself:
    uv run python -m exercises.stage8.analyst_agent
and type a question per line. Lesson: lessons/stage8/capstone_brief.html
"""

import json
import os
import re
import sys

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


SETTINGS = [
    "USE ROLE LEARN_READER",
    "USE SECONDARY ROLES NONE",
    "USE WAREHOUSE LEARN_WH",
    "ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30",
    "ALTER SESSION SET QUERY_TAG = 'learn-agent'",
]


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



def schema_context(conn) -> str:
    # TODO: read TABLE_NAME, COLUMN_NAME, DATA_TYPE for schema RAW from INFORMATION_SCHEMA.COLUMNS and return one line per table
    raise NotImplementedError("Write schema_context(): one line per table in LEARN_SNOWFLAKE.RAW with its columns and types.")


def answer(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict:
    # TODO: prepare(conn) once; system = SYSTEM + schema_context(conn) + a note that amounts are in cents; the Stage 4 loop with check_sql, a token budget and a "sql" list
    raise NotImplementedError("Write answer(): the Stage 4 loop with the schema in the system prompt, and the list of SQL it ran.")


if __name__ == "__main__":
    import anthropic
    import snowflake.connector
    from dotenv import load_dotenv

    load_dotenv()
    client = anthropic.Anthropic()
    conn = snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn"))
    for line in sys.stdin:
        question = line.strip()
        if not question:
            continue
        result = answer(client, conn, question)
        print(result["answer"])
        for statement in result["sql"]:
            print(f"  SQL: {statement}")
        print(f"  [{result['stop']}, {result['turns']} calls, {result['tokens']} tokens]")
