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
expected = _json_value(row[0]) if row else None
built.append({**case, "expected": expected})
```

Close the cursor in a `finally`. For a total in dollars, cast in the SQL: `SUM(AMOUNT)::FLOAT / 100`. Without the cast, the division gives a NUMBER with decimals, which Snowflake returns as a Decimal, and `_json_value` turns a Decimal into the text `"871.00"`, which the grader would then match as text instead of as a number.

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
            built.append({**case, "expected": _json_value(row[0]) if row else None})
    finally:
        cur.close()
    return built
```

If the live check says `order_count` is not 99, run your `order_count` SQL in a worksheet and check the table name.
