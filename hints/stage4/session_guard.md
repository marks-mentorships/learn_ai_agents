## Hint 1

Two halves, one cursor:

1. Run the five statements from the exercise, in order: role, secondary roles, warehouse, timeout, query tag.
2. Ask Snowflake what it set. `SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()` gives one row with two values. `SHOW PARAMETERS ... IN SESSION` gives one row per parameter, and the `LIKE` filter leaves only the one you want.

Return what Snowflake reports, not the strings you sent: the point of reading back is to catch a setting that did not take.

## Hint 2

`SHOW` output columns have lowercase names: `key`, `value`, `default`, `level`, `description`. Find `value` by name, as `describe_table` finds `name` and `type`:

```python
cur.execute("SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION")
names = [d[0].lower() for d in cur.description]
value = cur.fetchone()[names.index("value")]   # "30", a string
```

`int(value)` turns it into `30`. Put the cursor work in `try`/`finally` so `cur.close()` always runs.

Do not skip `USE SECONDARY ROLES NONE`. `USE ROLE` changes only the primary role, and secondary roles, which are `ALL` by default, authorize everything except `CREATE`. Over `[learn]` that would leave `ACCOUNTADMIN` able to delete or drop.

## Hint 3

```python
def prepare(conn) -> dict:
    cur = conn.cursor()
    try:
        cur.execute("USE ROLE LEARN_READER")
        cur.execute("USE SECONDARY ROLES NONE")
        cur.execute("USE WAREHOUSE LEARN_WH")
        cur.execute("ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30")
        cur.execute("ALTER SESSION SET QUERY_TAG = 'learn-agent'")
        cur.execute("SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()")
        role, warehouse = cur.fetchone()
        cur.execute("SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION")
        names = [d[0].lower() for d in cur.description]
        timeout = int(cur.fetchone()[names.index("value")])
    finally:
        cur.close()
    return {"role": role, "warehouse": warehouse, "timeout": timeout}
```

If the live check fails on `USE ROLE LEARN_READER`, the role is missing or not granted where it should be: finish Stage 2 of the Snowflake course, or run `uv run snowflake-learn catch-up 3` from the `snowflake` folder, and press `v` again.
