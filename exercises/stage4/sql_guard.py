"""Exercise: allow only read-only SQL.

run_sql (from Stage 2), ALLOWED_FIRST_WORDS and BLOCKED_WORDS are ready-made below.
You write check_sql() and guarded_run_sql().

TASK 1: write check_sql(sql) -> (allowed, reason). First remove everything that is
not code, replacing each piece with a space:
- comments: `-- ...` and `// ...` to the end of the line, and `/* ... */`
- single-quoted strings, where '' and a backslash followed by any character do not
  end the string: 'it''s', 'it\\'s'
- double-quoted names, where "" does not end the name: "DROP"
- dollar-quoted strings, $$ ... $$, when the $$ does not follow a letter, digit, _ or $
If a string, name or block comment is never closed, block the query. Then the query is
allowed only if:
- something is left: an empty query is blocked
- splitting on ; gives exactly one statement (one trailing ; is fine, two are not)
- there is no ->> left: Snowflake's pipe operator runs the statement after it, so
  SELECT 1 ->> REMOVE @s is two statements
- its first word is in ALLOWED_FIRST_WORDS
- no whole word is in BLOCKED_WORDS: UPDATE is blocked, updated_at is not
Compare words without regard to case. The reason names the rule broken, with one of
"unterminated", "empty", "statement", "first word", or the blocked word itself. When
the query is allowed, the reason can be anything, such as "ok".

TASK 2: write guarded_run_sql(conn, sql, limit=50) -> dict. If check_sql blocks the
query, return {"error": reason} without touching conn (no cursor, no query). Otherwise
return run_sql(conn, sql, limit).

The live check calls guarded_run_sql on your real Snowflake connection with
"DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS" and expects an "error" key back. Nothing
is sent to Snowflake and no row is touched.

`conn` is a Snowflake connection. The checker passes in a fake first, then a real one.
Lesson: lessons/stage4/defense_in_depth.html
"""

import re

ALLOWED_FIRST_WORDS = {"SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"}
BLOCKED_WORDS = {
    "INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "DROP", "ALTER", "GRANT", "REVOKE",
    "TRUNCATE", "COPY", "PUT", "GET", "CALL", "EXECUTE", "USE", "UNDROP",
}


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


def check_sql(sql: str) -> tuple[bool, str]:
    # TODO: remove comments, strings and quoted names, then check the statement count, the first word and the blocked words
    raise NotImplementedError("Write check_sql(): return (True, reason) for one read-only statement, (False, reason) otherwise.")


def guarded_run_sql(conn, sql: str, limit: int = 50) -> dict:
    # TODO: return {"error": reason} for a blocked query without touching conn, else run_sql(conn, sql, limit)
    raise NotImplementedError("Write guarded_run_sql(): check the SQL first, and only run it when check_sql allows it.")
