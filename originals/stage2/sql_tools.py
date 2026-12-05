"""Exercise: two Snowflake tools.

These are plain Python functions. Later exercises hand them to Claude as tools, so
whatever they return must turn into JSON with json.dumps.

TASK 1: write run_sql(conn, sql, limit=50).
- cur = conn.cursor(), then cur.execute(sql).
- columns: the first item of each entry in cur.description, such as "N".
- rows: cur.fetchmany(limit), each row turned into a list. Always pass limit.
- Snowflake hands back Decimal, date and datetime values, which json.dumps rejects.
  Keep None, str, int, float and bool as they are. Turn anything else into str(value).
- Close the cursor, even when execute fails (try/finally).
- Return {"columns": [...], "rows": [[...], ...]}.

TASK 2: write describe_table(conn, table).
- Run f"DESCRIBE TABLE {table}" on a new cursor and close it afterwards.
- Snowflake returns one row per column, with output columns name, type, kind,
  null?, default and more. Find the positions of "name" and "type" in
  cur.description (ignore case), not by assuming they come first.
- Return {"columns": [{"name": ..., "type": ...}, ...]}, one entry per row.

`conn` is a Snowflake connection. The checker passes in a fake connection first,
then your real [learn] connection. Lesson: lessons/stage2/tool_schemas.html
"""


def run_sql(conn, sql: str, limit: int = 50) -> dict:
    # TODO: run the SQL and return {"columns": [...], "rows": [...]}
    raise NotImplementedError("Write run_sql(): execute the SQL, read cur.description and cur.fetchmany(limit), close the cursor.")


def describe_table(conn, table: str) -> dict:
    # TODO: run DESCRIBE TABLE and return {"columns": [{"name": ..., "type": ...}]}
    raise NotImplementedError("Write describe_table(): run DESCRIBE TABLE, read the name and type columns, close the cursor.")
