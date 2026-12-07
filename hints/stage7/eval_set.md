## Hint 1

Two parts:

1. `CASES` is a plain list of dicts. Each has an `id`, a `question` in words and a `sql` that returns the true answer in its first column. Look at the data first so you know the status values, for example `SELECT DISTINCT STATUS FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS`. Use `COUNT(*)` for most cases.
2. `build_cases` loops over the cases. For each one it checks the SQL, runs it and keeps the first cell of the first row as `"expected"`.

## Hint 2

The loop body, with one cursor for all cases:

```python
allowed, reason = check_sql(case["sql"])
if not allowed:
    raise ValueError(f"case {case['id']!r} is blocked: {reason}")
cur.execute(case["sql"])
row = cur.fetchone()          # None when the query returns no row
value = row[0] if row else None
built.append({**case, "expected": _json_value(value)})
```

Close the cursor in a `finally`. For a total in dollars, `SUM(AMOUNT) / 100` is a NUMBER with decimals, and Snowflake returns it as a `Decimal`. `_json_value` would turn a `Decimal` into text (`"871.00"`), and the grader would then match it as text. So convert it before `_json_value` (`Decimal` is already imported in the scaffold):

```python
if isinstance(value, Decimal):
    value = int(value) if value == int(value) else float(value)
```

A `::FLOAT` cast in the SQL, as in `SUM(AMOUNT)::FLOAT / 100`, also gives a plain number, but your code does not depend on it.

## Hint 3

```python
CASES: list[dict] = [
    {"id": "order_count", "question": "How many orders are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
    {"id": "completed_orders", "question": "How many orders in LEARN_SNOWFLAKE.RAW.RAW_ORDERS have the status completed?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE STATUS = 'completed'"},
    {"id": "returned_orders", "question": "How many orders in LEARN_SNOWFLAKE.RAW.RAW_ORDERS have the status returned?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE STATUS = 'returned'"},
    {"id": "customer_count", "question": "How many customers are in LEARN_SNOWFLAKE.RAW.RAW_CUSTOMERS?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_CUSTOMERS"},
    {"id": "payment_count", "question": "How many payments are in LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS"},
    {"id": "credit_card_total", "question": "What is the total of the credit_card payments in LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS, in dollars? The amount column is in cents.",
     "sql": "SELECT SUM(AMOUNT)::FLOAT / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS WHERE PAYMENT_METHOD = 'credit_card'"},
]


def build_cases(conn, cases=CASES) -> list[dict]:
    built = []
    cur = conn.cursor()
    try:
        for case in cases:
            allowed, reason = check_sql(case["sql"])
            if not allowed:
                raise ValueError(f"case {case['id']!r} is blocked: {reason}")
            cur.execute(case["sql"])
            row = cur.fetchone()
            value = row[0] if row else None
            if isinstance(value, Decimal):
                value = int(value) if value == int(value) else float(value)
            built.append({**case, "expected": _json_value(value)})
    finally:
        cur.close()
    return built
```

If the live check says `order_count` is not 99, run your `order_count` SQL in a worksheet and check the table name.
