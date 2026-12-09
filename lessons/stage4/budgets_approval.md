# Budgets and approval

> **Before you start.** As in the last lesson, this needs `LEARN_SNOWFLAKE.RAW` and the role `LEARN_READER`. If you did the Snowflake course you already have them. Otherwise run `uv run ai-agents-learn setup` once from the course folder. The live check runs over `[learn]`, or over `[learn_svc]` if you set `SNOWFLAKE_CONNECTION=learn_svc` in `.env` in the course folder.

The last lesson limited what the agent's SQL can do. This one limits what the agent itself can spend, and puts a person in front of the queries that matter.

## max_turns is not a budget

Your Stage 3 loop stops after `max_turns` calls. That caps the number of calls, not their size. Every call resends the whole conversation, so the tenth call of a run costs far more than the first, and one wide result, such as a `SHOW TABLES` with a dozen columns per row, makes every later call bigger. Two runs with the same number of turns can differ in cost by ten times.

What you pay for is tokens, and every reply tells you how many it used.

## Reading usage

Each response from the Messages API has a `usage` object ([Messages API](https://platform.claude.com/docs/en/api/messages)):

```python
reply.usage.input_tokens    # tokens sent: system prompt, tools and the whole conversation so far
reply.usage.output_tokens   # tokens Claude wrote, thinking included
```

`claude-haiku-5-5` thinks by default, and thinking is "billed as output tokens, even when the thinking text isn't returned to you" ([extended thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)). So a reply with one short sentence of text can still report a few hundred output tokens. `output_tokens` is the total used for billing, so add it as it is.

If you later turn on prompt caching, cached input is reported separately, in `cache_creation_input_tokens` and `cache_read_input_tokens`, and the total input is the sum of the three. The course does not use caching, so `input_tokens + output_tokens` is the whole count.

## Where the budget check goes

```python
tokens += reply.usage.input_tokens + reply.usage.output_tokens
if reply.stop_reason != "tool_use":
    return {..., "stop": reply.stop_reason, "tokens": tokens}
if tokens > max_total_tokens:
    return {..., "stop": "budget", "tokens": tokens}
# run the tools, then loop
```

![The running total of input_tokens plus output_tokens grows from 2,700 after call 1 to 8,000, 16,100 and 26,500 after call 4, which crosses max_total_tokens = 20,000, so the run returns stop "budget" with tokens 26,500 and runs no tools. Before that, each run_sql goes through check_sql and approve(sql), and a block or a no comes back as an is_error result.](../../images/stage4/budgets_approval/token_budget.png)

- **After the call.** You only learn what a call cost once it returns. The call that crosses the line is already paid for, so a budget is a soft cap: a run can end a little over it, by at most one call.
- **Before the tools.** A run that is over budget sends no more queries to Snowflake and makes no more calls.
- **After the stop check.** If Claude has already answered, there is nothing left to save, so the answer comes back with its real stop reason.
- **`stop: "budget"` is a result, not an error.** The caller sees why the run ended and how many tokens it used, and can decide to ask again with a bigger budget.

What does the default of 20,000 tokens mean in money? At the Claude Haiku 5.5 prices in the course README ($0.10 per million input tokens, $0.50 per million output tokens), 20,000 input tokens cost $0.002 and 20,000 output tokens would cost $0.01. A run stops at around a cent at worst, plus the one call that crossed the line. With a larger model in `AGENT_MODEL`, the same budget in tokens costs more, which is a good reason to count tokens and not calls.

## Blocked queries come back as results

`run_tool` in this exercise calls `check_sql` before `run_sql`. A blocked query becomes an error result, the same shape as the errors in Stage 3:

```python
{"type": "tool_result", "tool_use_id": "toolu_01A",
 "content": "Query blocked: first word DELETE is not allowed: ...", "is_error": True}
```

Claude reads the reason and can try a `SELECT` instead. The loop does not stop, and nothing reaches Snowflake.

## A person in the loop

Some actions are worth a pause even when they are allowed: a query on a large table, anything that writes, anything that costs money or cannot be undone. The simplest guard there is to ask. Your `run_agent` takes a function:

```python
def approve(sql: str) -> bool: ...
```

and calls it before every `run_sql`. In a terminal it could be:

```python
approve = lambda sql: input(f"Run {sql}? [y/N] ").strip().lower() == "y"
```

When the answer is no, the query does not run, and Claude still needs a `tool_result` for that `tool_use`, so it gets one:

```python
{"type": "tool_result", "tool_use_id": block.id,
 "content": "The user did not approve this query.", "is_error": True}
```

The loop goes on. Claude can then say what it wanted to run and why, and the person can rephrase the question.

`describe_table` is not gated. It reads column names, it is cheap, and asking about it would train the person to press `y` without reading. Gate what matters, not everything.

You have seen this pattern already. In Claude Code, Bash commands need your approval, except a built-in set of read-only commands ([Claude Code permissions](https://code.claude.com/docs/en/permissions)). Cursor's agent also asks before running a terminal command you have not allowed. The reason is the same as here: the model chose the command, and a person who can read it is the last check before it runs.

## Putting it together

A careful agent uses every layer from this stage:

1. `prepare(conn)` from `session_guard`: read-only role, warehouse, timeout, query tag.
2. The loop from `token_budget`: `check_sql` on every query and a token budget.
3. `approve(sql)` from `human_approval` for the queries a person should see.

Each exercise builds one layer, so each one can be tested on its own.

## What the checks cost

The `token_budget` live check asks how many rows are in `RAW_ORDERS`. It usually takes 2 or 3 calls: one `COUNT(*)`, sometimes a `describe_table` first, then the answer. Say 3 calls with 4,000 input tokens between them and 900 output tokens, thinking included. At the README prices that is 4,000 x $0.10 / 1,000,000 = $0.0004 for input plus 900 x $0.50 / 1,000,000 = $0.00045 for output: under $0.001 per live check, or about 1,100 checks for one dollar. It is far below the 20,000-token budget, so the run ends on `end_turn`. The `COUNT(*)` comes from your Snowflake trial credits. `human_approval` has no live check and costs nothing.

## Common pitfalls

- **Counting calls instead of tokens.** `max_turns` stays, but it is not a budget.
- **Checking the budget after the tools run.** By then the query has gone to Snowflake.
- **Using `>=`.** A run that lands exactly on the budget is not over it.
- **Forgetting the denied `tool_result`.** Every `tool_use` needs one, or the next call is rejected.
- **Stopping the loop on a denial.** Claude should get the chance to explain or suggest something else.
- **Gating everything.** A person asked about every metadata lookup stops reading the prompts.

## Walkthrough

1. Open `exercises/stage4/token_budget.py`. `SYSTEM`, `TOOLS`, `run_sql`, `describe_table` and `check_sql` are ready-made. Write `run_tool`, then `run_agent` with the budget. Press `v`. The live check expects `99` in the answer and `stop` equal to `end_turn`. If the answer has no 99 in it, Claude worded it differently: press `v` again.
2. Open `exercises/stage4/human_approval.py`. `run_tool` is ready-made. Write `run_agent` with `approve` before every `run_sql`. Press `v`. There is no live check: the fixed check passes in an `approve` that says yes or no on cue.

![On stop_reason tool_use, describe_table goes straight to run_tool, while run_sql waits for approve(sql): yes runs it, no sends a tool_result with "The user did not approve this query." and is_error true. All tool_results go back in one user message for the next turn, and end_turn returns the answer.](../../images/stage4/human_approval/approve_gate.png)
