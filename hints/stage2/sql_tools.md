## Hint 1

Both functions follow the same four steps: open a cursor, `execute`, read the result, close the cursor. Put the close in a `finally` block so it runs even when the SQL fails.

`cur.description` is a list with one entry per output column. The first item of each entry is the column name.

## Hint 2

For `run_sql`, the rows come from `cur.fetchmany(limit)`. Each row is a tuple, so turn it into a list. Snowflake gives back `Decimal` for numbers with decimals and `date` for dates, and `json.dumps` rejects both, so convert each value:

```python
def _json_value(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)
```

For `describe_table`, find where `name` and `type` sit in the output:

```python
names = [d[0].lower() for d in cur.description]
name_at, type_at = names.index("name"), names.index("type")
```

## Hint 3

The full file below the docstring:

```python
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
```

If the live check says a table "does not exist", run `uv run ai-agents-learn setup` once from the course folder (it creates the tables). If it cannot connect at all, check the `[learn]` connection in `~/.snowflake/connections.toml`.
