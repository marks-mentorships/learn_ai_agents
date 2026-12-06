## Hint 1

Three pieces, each small:

- `get_conn` keeps the connection in the module variable `_conn`. It needs `global _conn` to assign it. Open and prepare only when `_conn is None`.
- A tool is the function with `@mcp.tool()` on the line above it. Keep the type hints and the docstring: they become the input schema and the description.
- Inside each tool, check first, then run. Every failure Claude should read is a `ToolError`.

## Hint 2

The shape of `run_sql`:

```python
@mcp.tool()
def run_sql(sql: str) -> dict:
    """...keep the docstring..."""
    allowed, reason = check_sql(sql)
    if not allowed:
        raise ToolError(f"Query blocked: {reason}")
    try:
        return query(get_conn(), sql)
    except Exception as e:
        raise ToolError(f"{type(e).__name__}: {e}") from e
```

Why not `ValueError`? The client would get only `Error executing tool run_sql`, with no reason. `describe_table` is the same, except it checks `f"DESCRIBE TABLE {table}"`, the statement it is about to run, and returns `describe(get_conn(), table)`.

## Hint 3

```python
def get_conn():
    global _conn
    if _conn is None:
        conn = snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn"))
        prepare(conn)
        _conn = conn
    return _conn


@mcp.tool()
def run_sql(sql: str) -> dict:
    """Run one read-only SELECT or SHOW query on Snowflake and get back the column names and up to 50 rows.
    Always use fully qualified table names, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."""
    allowed, reason = check_sql(sql)
    if not allowed:
        raise ToolError(f"Query blocked: {reason}")
    try:
        return query(get_conn(), sql)
    except Exception as e:
        raise ToolError(f"{type(e).__name__}: {e}") from e


@mcp.tool()
def describe_table(table: str) -> dict:
    """Get the column names and types of one Snowflake table, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS.
    Use it before writing SQL when you do not know the columns."""
    allowed, reason = check_sql(f"DESCRIBE TABLE {table}")
    if not allowed:
        raise ToolError(f"Query blocked: {reason}")
    try:
        return describe(get_conn(), table)
    except Exception as e:
        raise ToolError(f"{type(e).__name__}: {e}") from e
```

`prepare` runs before `_conn` is set, so a connection whose settings failed is never kept: the next call tries again.
