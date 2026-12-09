# The capstone brief

> **Before you start.** The live checks in this stage call Claude and Snowflake, so they need what Stage 4 and Stage 7 needed: `ANTHROPIC_API_KEY` in `.env` in the course folder, and `LEARN_SNOWFLAKE.RAW` with the role `LEARN_READER` from the Snowflake course or `uv run ai-agents-learn setup`. The live checks run over `[learn]`, or over `[learn_svc]` if you set `SNOWFLAKE_CONNECTION=learn_svc` in `.env`. The fixed checks need neither.

You built the parts one at a time: a call, a prompt, tools, a loop, a guard, a server, an eval. This stage puts them in one program and asks a question of it you could not answer by reading the code: is it any good?

## The brief

Build a **data analyst agent** for `LEARN_SNOWFLAKE.RAW`. A person types a question in plain words. The agent works out the SQL, runs it, and answers in a sentence. It must:

1. **Know the data.** It starts each run with a map of the tables and columns, and with the one fact the column names do not say: amounts are in cents.
2. **Use tools.** `run_sql` and `describe_table`, in a loop that stops on an answer, on `max_turns` or on a token budget.
3. **Stay inside guardrails.** Every `run_sql` statement goes through `check_sql`, and runs as `LEARN_READER` with secondary roles `NONE`, a timeout and a query tag, set once by `prepare`.
4. **Show its work.** It returns the SQL it tried, blocked statements included.
5. **Be measured.** A set of cases with known answers, one of them a join, and a pass rate you can compare before and after a change.

There are two files, `analyst_agent.py` and `analyst_eval.py`, and two checks.

## What each stage gave you

| Stage | You wrote | Where it is in the capstone |
| --- | --- | --- |
| 1 | A call to the Messages API, a system prompt | The system prompt: rules, the schema and the unit |
| 2 | Tools, specs, the tool round trip | `TOOLS`, `run_sql` and `describe_table` |
| 3 | The agent loop, stop conditions, tool errors | The loop in `answer`, `stop` and `is_error` results |
| 4 | `check_sql`, `prepare`, a token budget | Ready-made guard and session, `max_total_tokens` |
| 5 | An MCP server | An extension, below |
| 6 | Cortex Agents | An extension, below |
| 7 | `build_cases`, `grade`, `run_evals` | Ready-made in `analyst_eval.py`; you write the cases |

The ready-made code in each file is what you wrote in those stages. Your job here is the joining.

## Context: the map of the data

In Stage 4 the agent found the tables by calling `describe_table` for each one, and every call cost a turn and added a result to every later request. The capstone gives it the map in advance. `schema_context(conn)` reads `LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS` for the schema `RAW`, ordered by table and then by column position, and returns one line per table:

```text
RAW_CUSTOMERS: ID NUMBER, FIRST_NAME TEXT, LAST_NAME TEXT
RAW_ORDERS: ID NUMBER, USER_ID NUMBER, ORDER_DATE DATE, STATUS TEXT
RAW_PAYMENTS: ID NUMBER, ORDER_ID NUMBER, PAYMENT_METHOD TEXT, AMOUNT NUMBER
```

Snowflake's `COLUMNS` view "only displays objects for which the current role for the session has been granted access privileges" ([COLUMNS view](https://docs.snowflake.com/en/sql-reference/info-schema/columns)). So run it after `prepare`: as `LEARN_READER` it lists the tables that role can read, which are the tables the agent can query. A table the agent cannot read is not in its map. The view's `DATA_TYPE` is the standard Snowflake type, so an `INTEGER` column shows as `NUMBER` and a `VARCHAR` as `TEXT`.

The map goes in the system prompt, once, before the loop. The system prompt is the right place: it is the same on every call, and it is the instruction part of the request ([Messages API](https://platform.claude.com/docs/en/api/messages)).

The map has no units. `AMOUNT` holds `1000` for ten dollars, and nothing in the name says so. Ask "what is the total credit card payment in dollars?" without that fact and an agent that is otherwise right answers `87100`. So the system prompt says it in a sentence: every amount column is in cents. The fixed check requires that sentence in the system prompt. The live check only looks for `871` in the answer, so it would also pass an answer of `87100`: run the file (below), ask the question yourself and read the answer.

## The loop, with a list of what it ran

`answer(client, conn, question, max_turns=8, max_total_tokens=20000)` is your Stage 4 loop. Read its order again:

1. `prepare(conn)`, once. Then build the system prompt once.
2. Call Claude with `system`, `tools` and the messages so far. Append `reply.content` unchanged.
3. Add `usage.input_tokens + usage.output_tokens` to the total.
4. A `stop_reason` other than `tool_use` ends the run with that reason, usually `end_turn`.
5. A total over `max_total_tokens` ends it with `budget`, before the tools of that reply run.
6. Otherwise run every `tool_use` block, put all the results in one user message, and go round again. After `max_turns` calls the run ends with `max_turns`.

![answer(client, conn, question) runs prepare(conn) once, which sets LEARN_READER with secondary roles NONE, LEARN_WH, a 30-second timeout and the query tag learn-agent, and builds the system prompt once, with the SYSTEM rules, the schema_context(conn) map of the tables and the sentence that every amount column is in cents. Then the loop of up to max_turns = 8 calls runs messages.create with system, tools and max_tokens=1024. A stop_reason other than tool_use returns the answer; otherwise tokens above 20,000 stop the run with "budget" before the tools run, and if not, every tool_use block runs: run_sql goes through check_sql first and then runs as LEARN_READER, a blocked query comes back as an is_error result, and describe_table is not listed. Every run_sql statement, blocked ones too, is added to the sql list, and the run returns answer, sql, turns, stop and tokens.](../../images/stage8/capstone_brief/analyst_agent.png)

The new part is the list. Every `run_sql` statement is added to `sql` as the tools run, in order, blocked ones too. A blocked statement still comes back to Claude as a `tool_result` with `"is_error": true`, so it can read why and write a `SELECT` instead ([handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)). The list is for you. A wrong answer is nearly always a wrong query, and the list lets you read the query without a debugger. A statement from a reply that stopped on the budget never ran, so it is not in the list.

You can use the agent yourself. The file ends with a block that reads one question per line:

```python
if __name__ == "__main__":
    ...
    for line in sys.stdin:
        question = line.strip()
        if not question:
            continue
        result = answer(client, conn, question)
        print(result["answer"])
        for statement in result["sql"]:
            print(f"  SQL: {statement}")
        print(f"  [{result['stop']}, {result['turns']} calls, {result['tokens']} tokens]")
```

Run `uv run python -m exercises.stage8.analyst_agent`, type a question, and press Enter. The checker does not run it.

## Evals: is it any good?

The second file asks the agent six or so questions with answers you know, and counts the ones it gets right. `build_cases`, `grade` and `run_evals` are the Stage 7 code. You write two things.

**The cases.** Cover different ways to be wrong: a plain count, a filter on a value, a total that needs the cents unit, and at least one **join**. A join is where an analyst agent fails in ways a single table never shows: it picks a wrong key, or counts an order twice because the order has two payments. A set of five single-table cases can pass at 5 of 5 and say nothing about that. Pick a join whose answer no single-table count gives: in the model set it is the number of completed orders paid by credit card, 37, while the card-only counts are 51 and 55. Write the ground-truth SQL carefully: `COUNT(DISTINCT O.ID)` counts orders, `COUNT(*)` after a join counts payments. Also check the neighbours of each expected value: `grade` accepts a number within 1%, so with an expected 100 an answer of 99 passes, and a case on a small count such as 13 is stricter.

![The question "How many completed orders were paid by credit card?" needs RAW_ORDERS filtered to STATUS = completed (67 of 99 orders) joined on P.ORDER_ID = O.ID to RAW_PAYMENTS filtered to PAYMENT_METHOD = credit_card (55 of 113 payments). After the join, COUNT(*) gives 39 because it counts payments, and COUNT(DISTINCT O.ID) gives 37 because it counts orders, which is the expected value. The single-table counts on RAW_PAYMENTS, 55 credit card payments and 51 orders with a card payment, are neither the answer, so this case catches an agent that skips the join.](../../images/stage8/capstone_brief/join_case.png)

**The wrapper.** `evaluate(client, conn)` runs `prepare`, builds the cases and calls `run_evals` with an `agent` that runs your `answer`. The same `run_evals` can later grade a different agent on the same cases, which is how you compare two versions.

The checker prints only the count. To read the cases yourself, run `uv run python -m exercises.stage8.analyst_eval`: the file ends with a block that runs `evaluate` and prints, for every case, the id, PASS or FAIL, the reason and the answer. It costs about what the live check costs.

When a case fails, read its reason and answer there. To see the SQL the agent ran, ask that question in `uv run python -m exercises.stage8.analyst_agent`, which prints it. Either the agent made a mistake, or the case did. Do not widen the tolerance to make a report green.

## Extending it

- **Behind MCP (Stage 5).** Move `run_sql` and `describe_table` into the MCP server you wrote and let `answer` call them through the session. The guard and the role then live in the server, where every client passes through them. The loop barely changes: the tool list comes from the server, and the results come back through it.
- **A Cortex Agent (Stage 6).** The same job with Snowflake running the loop. You describe the data in a semantic view for Cortex Analyst and Snowflake plans, queries and answers inside your account's governance. The cases in `analyst_eval.py` stay the same: your eval does not care who the agent is, only what it answers. That is the reason to keep the eval in a separate function from the agent. Cortex Agents need a credit card on a trial account; see the Stage 6 lessons.
- **Harder cases.** Add a question with a date range, one with an ambiguous word ("returned" or also "return_pending"?), and one the data cannot answer. For the last one, the right answer is that it cannot be answered.

## What the checks cost

- The fixed checks for all three functions run against fakes, free.
- The live check for `answer` makes one real run: `prepare`, the schema query, then 2 to 4 calls to Claude and one or two queries on `LEARN_WH`. At the README prices for `claude-haiku-5-5` ($0.10 per million input tokens, $0.50 per million output tokens), a run of 3 calls with 5,000 input tokens between them and 900 output tokens costs 5,000 x $0.10 / 1,000,000 = $0.0005 plus 900 x $0.50 / 1,000,000 = $0.00045, about $0.001.
- The live check for `evaluate` runs every case, and each case is one run like that, with a few more calls for a join. Six cases are about $0.006, and under $0.01 if the join cases take extra turns. Each case also runs its ground-truth query and the agent's queries on `LEARN_WH`, a few seconds from your trial credits.
- Every time you change the prompt and run the set again, you pay that again. The budget in `answer` still caps each case.

## Common pitfalls

- **Reading the schema before `prepare`.** The view shows what the current role can see, so run `prepare` first.
- **Calling `prepare` or `schema_context` in the loop.** Once, before the loop.
- **Forgetting the unit.** The agent reports `87100` for "dollars" and every other total is off by 100.
- **Listing only the statements that ran.** A blocked statement is the one you most want to see.
- **A join case with a loose count.** `COUNT(*)` after a join counts payments, not orders.
- **A second prompt for the eval.** Ask the agent the question as a user would. Do not add hints that only the eval gets.

## Walkthrough

1. Open `exercises/stage8/analyst_agent.py`. The tools, `check_sql` and `prepare` are ready-made. Write `schema_context`, then `answer`. Press `v`. The fixed checks use a fake client and a fake connection. The live check asks for the credit card total in dollars and expects `871` and `end_turn`. It only looks for `871` in the answer, so `87100` would pass too: the fixed check is what requires the cents sentence in your system prompt. If the answer is worded differently, press `v` again. To read the answer, run the file in step 2 and ask the same question.
2. Try the agent: `uv run python -m exercises.stage8.analyst_agent`. Ask the credit card question, then something the eval does not cover, and read the SQL it prints.
3. Open `exercises/stage8/analyst_eval.py`. The grader, `build_cases`, `run_evals` and the import of your `answer` are ready-made. Write `CASES` with at least 5 cases, one of them a join, then `evaluate`. Press `v`. The live check expects at least 5 cases and at least 4 of them passed: a count, not a rate, so keep the pass rate high yourself as you add cases.
4. Run `uv run python -m exercises.stage8.analyst_eval` and read the `reason` and the `answer` of any case that failed. Ask that question in `analyst_agent` to see the SQL the agent ran for it.

## Docs

- [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)
- [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)
- [Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)
- [COLUMNS view (Snowflake)](https://docs.snowflake.com/en/sql-reference/info-schema/columns)
