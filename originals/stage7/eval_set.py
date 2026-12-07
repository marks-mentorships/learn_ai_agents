"""Exercise: ground truth from SQL.

check_sql (the sql_guard solution), prepare (the session_guard solution), _json_value and
summary are ready-made below. You write CASES and build_cases().

TASK 1: write CASES, a list of at least 5 dicts {"id": str, "question": str, "sql": str}.
The question is what you would ask the agent, in plain words, about LEARN_SNOWFLAKE.RAW.
The sql is a read-only query that returns the true answer in the first column of its
first row, such as a COUNT(*). Ids are unique. Two ids are required:
    order_count      SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS
    completed_orders orders with the status 'completed'
Look at the data first, with the tools from earlier stages, so you know the tables and
the status values. The tables are RAW_CUSTOMERS, RAW_ORDERS and RAW_PAYMENTS.
A ::FLOAT cast, as in SUM(AMOUNT)::FLOAT / 100, also keeps a result a plain number.

TASK 2: write build_cases(conn, cases=CASES) -> list[dict]. For every case, run
check_sql on its sql. If it is blocked, raise ValueError with the case id in the
message and run nothing for that case. Otherwise run the sql and return the cases, each
with an "expected" key added: the first column of the first row (None when the query
returns no row). A Decimal, which Snowflake returns for a NUMBER with decimals such as
SUM(AMOUNT) / 100, becomes an int when it is a whole number and a float otherwise, so
that expected stays a number. Then convert the value with _json_value. Keep every other
key as it was.

The live check calls summary(conn), which runs prepare, then your build_cases, on your
real Snowflake connection. It expects order_count to be 99 and at least 5 cases. Only
read-only queries run.

`conn` is a Snowflake connection. The checker passes in a fake first, then a real one.
Lesson: lessons/stage7/why_evals.html
"""

import re
from decimal import Decimal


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


CASES: list[dict] = [
    # TODO: at least 5 dicts {"id", "question", "sql"}; ids unique; include "order_count" and "completed_orders"
]


def build_cases(conn, cases=CASES) -> list[dict]:
    # TODO: for each case, check_sql the sql (ValueError naming the case id if blocked), run it, and set "expected" to the first cell of the first row
    raise NotImplementedError("Write build_cases(): run each case's SQL and return the cases with an expected value.")


def summary(conn) -> dict:
    prepare(conn)
    built = build_cases(conn)
    expected = {case["id"]: case["expected"] for case in built}
    return {"cases": len(built), "order_count": expected["order_count"]}
