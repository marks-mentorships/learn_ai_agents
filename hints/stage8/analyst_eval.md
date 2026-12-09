## Hint 1

`build_cases` and `run_evals` are ready-made, so there is little to write.

`CASES`: copy the shape from your `eval_set` exercise. Think about what an analyst agent gets wrong, and write a case for each:

- a plain count (`COUNT(*)`);
- a filter on a value (`STATUS = 'completed'`);
- a unit (`AMOUNT` is in cents: ask for dollars, divide by 100 in the SQL);
- a JOIN of two tables, such as orders and payments, whose answer no single-table count gives (completed orders paid by credit card, say). The question must not name the tables or the join: a real user would not.

`grade` accepts a number within 1%, so with an expected 100 an answer of 99 passes. Prefer cases whose neighbouring numbers are further apart, such as a count of 13.

`evaluate(client, conn)`: `prepare(conn)`, then `build_cases(conn, CASES)`, then `run_evals(client, conn, cases, agent=...)`. The agent is a function with the arguments `(client, conn, question)` that returns what `answer(client, conn, question)` returns.

## Hint 2

Run `prepare(conn)` first: the ground-truth SQL then runs as `LEARN_READER`, like the agent's. `answer` calls `prepare` again for every question, which is harmless.

```python
def evaluate(client, conn) -> dict:
    prepare(conn)
    cases = build_cases(conn, CASES)

    def agent(client, conn, question):
        return answer(client, conn, question)

    return run_evals(client, conn, cases, agent=agent)
```

For the join case, a total over two tables needs a `JOIN ... ON P.ORDER_ID = O.ID`. Count `DISTINCT O.ID` when you count orders, because an order can have several payments.

## Hint 3

```python
CASES: list[dict] = [
    {"id": "order_count", "question": "How many orders are there?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
    {"id": "completed_orders", "question": "How many orders are completed?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE STATUS = 'completed'"},
    {"id": "shipped_orders", "question": "How many orders have shipped?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE STATUS = 'shipped'"},
    {"id": "credit_card_total", "question": "What is the total of the credit card payments, in dollars?",
     "sql": "SELECT SUM(AMOUNT)::FLOAT / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS WHERE PAYMENT_METHOD = 'credit_card'"},
    {"id": "completed_orders_paid_by_card", "question": "How many completed orders were paid by credit card?",
     "sql": "SELECT COUNT(DISTINCT O.ID) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS O JOIN LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS P ON P.ORDER_ID = O.ID WHERE O.STATUS = 'completed' AND P.PAYMENT_METHOD = 'credit_card'"},
    {"id": "completed_order_revenue", "question": "What is the total payment amount in dollars for orders with the status completed?",
     "sql": "SELECT SUM(P.AMOUNT)::FLOAT / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS O JOIN LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS P ON P.ORDER_ID = O.ID WHERE O.STATUS = 'completed'"},
]


def evaluate(client, conn) -> dict:
    prepare(conn)
    cases = build_cases(conn, CASES)

    def agent(client, conn, question):
        return answer(client, conn, question)

    return run_evals(client, conn, cases, agent=agent)
```

The live check expects at least 5 cases and at least 4 of them passed. A case that fails is information: run `uv run python -m exercises.stage8.analyst_eval` and read its `reason` and answer, ask that question in `uv run python -m exercises.stage8.analyst_agent` to see the SQL the agent ran, and decide whether the agent or the case is wrong.
