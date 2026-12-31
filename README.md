# Learn AI Agents

An interactive, rustlings-style CLI for working with AI agents on data. You read how coding agents work, then build a small agent yourself with the Anthropic Python SDK, and a checker confirms each exercise.

## Before you start

Previous course: [Learn Snowflake](https://github.com/marks-mentorships/learn_snowflake). Next course: [Learn Capstone](https://github.com/marks-mentorships/learn_capstone).

This course queries Snowflake, so you need a Snowflake account with a connection named `learn`, the tables `RAW_CUSTOMERS`, `RAW_ORDERS` and `RAW_PAYMENTS` in `LEARN_SNOWFLAKE.RAW`, the warehouse `LEARN_WH` and the read-only role `LEARN_READER`. If you did the Snowflake course you already have these objects. Otherwise open a free trial and run `uv run ai-agents-learn setup` once from this folder: see [Setup](#setup).

Stage 4 needs `LEARN_READER`, granted to `LEARN_ROLE`. Stages 2 and 3 need only the tables. The Cortex Code lesson uses the same `learn` connection.

Stage 5 builds on Stage 4. Its MCP server ships with the Stage 4 guard `check_sql` and the session settings from `prepare` ready-made: `USE ROLE LEARN_READER`, `USE SECONDARY ROLES NONE`, `USE WAREHOUSE LEARN_WH`, the 30-second timeout and a query tag, now `learn-mcp`. Finish Stage 4 first. The Snowflake objects are the same as Stage 4's.

Stages 7 and 8 also build on Stage 4: their scaffolds ship the guard `check_sql` and the session `prepare` ready-made, and the Stage 8 capstone joins the pieces from Stages 1 to 7 in one agent. Finish Stage 4 first. Both stages ask questions about `LEARN_SNOWFLAKE.RAW` only, with the Snowflake objects from Stage 4. Stage 6 is lessons only: it needs nothing, and the course never connects to Cortex Agents or Snowflake CoWork for you. On a trial account those features stay off until you add a credit card, which does not end the trial, so you can read the lessons without one.

You should already be comfortable with:

- **Python.** Functions, dicts and lists. The course teaches the Anthropic SDK, not Python basics.
- **SQL.** `SELECT`, `WHERE` and `GROUP BY`. The agent you build writes Snowflake SQL.
- **A terminal.** You run one command to start the course.

You also need an Anthropic API key from the [Claude Console](https://platform.claude.com/). The live checks make real calls with it. See [Cost](#cost).

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Python 3.11 or later
- An Anthropic API key
- A Snowflake trial account with a `learn` connection (from the Snowflake course, or [Setup](#setup))
- For Stages 2 and 3: the tables in `LEARN_SNOWFLAKE.RAW` (the Snowflake course has them, or `uv run ai-agents-learn setup` creates them)
- For Stage 4: those tables and the role `LEARN_READER` (same two ways)
- For Stage 5: the same as Stage 4, with Stage 4 of this course done
- For Stages 7 and 8: the same as Stage 4, with Stage 4 of this course done, plus the API key. Stage 8 builds on Stage 4 and uses the Stage 7 eval runner
- For Stage 6: nothing. It is lessons only; a credit card on a trial account is needed only if you want to try Cortex Agents yourself
- [VSCode](https://code.visualstudio.com/) (recommended editor)

## Setup

**1. Clone the repo and open the course folder:**

```bash
git clone https://github.com/marks-mentorships/learn_ai_agents.git
cd learn_ai_agents
code .
```

**2. Install the course:**

```bash
uv sync
```

This installs the Anthropic SDK, the official MCP Python SDK (`mcp>=2.0`, used in Stage 5), the shared course engine [learn_engine](https://github.com/marks-mentorships/learn_engine) and the `ai-agents-learn` command. The engine comes straight from GitHub, so `git` must be installed. If you cloned the course before it used the engine, run `git pull` and `uv sync` again. Your progress is kept.

**3. Add your API key.**

```bash
cp .env.example .env
```

Open `.env` and fill in your key:

```
ANTHROPIC_API_KEY=sk-ant-...
AGENT_MODEL=claude-haiku-5-5
```

`.env` is in `.gitignore`. Never commit it, and never paste the key into an exercise file or a chat.

`AGENT_MODEL` picks the model for the live checks. The default is `claude-haiku-5-5`, which is fast and cheap. Leave it as it is unless you want to try another model.

**4. Set up Snowflake.** Skip this step if you did the [Snowflake course](https://github.com/marks-mentorships/learn_snowflake) and kept its `learn` connection and objects.

Open a free [Snowflake trial](https://signup.snowflake.com/). The lesson [Sign up and connect](https://github.com/marks-mentorships/learn_snowflake/blob/main/lessons/stage0/sign_up.md) in the Snowflake course walks through the sign-up and finding your account identifier. Then create `~/.snowflake/connections.toml` with a block named `learn`:

```toml
[learn]
account = "myorg-myaccount"
user = "YOUR_USER_NAME"
password = "YOUR_PASSWORD"
authenticator = "username_password_mfa"
warehouse = "COMPUTE_WH"
```

Make the file private:

```bash
chmod 600 ~/.snowflake/connections.toml
```

The file lives in your home folder. Never copy it into the course folder and never commit it. To use a different connection name, set `SNOWFLAKE_CONNECTION=othername`. The default is `learn`. If your login uses MFA, read the token caching note under [How exercises work](#how-exercises-work), or each check will ask for an approval.

Then build the course's Snowflake objects, once, from this folder:

```bash
uv run ai-agents-learn setup
```

`setup` runs `setup/snowflake.sql` as `ACCOUNTADMIN`. It creates the role `LEARN_ROLE`, a resource monitor `LEARN_MONITOR` (10 credits), the warehouse `LEARN_WH` (XSMALL), the database `LEARN_SNOWFLAKE` with the schemas `WORK` and `RAW`, the read-only role `LEARN_READER`, and the tables `RAW_CUSTOMERS` (100 rows), `RAW_ORDERS` (99) and `RAW_PAYMENTS` (113), loaded from `data/`. It is safe to run again, and it leaves the same row counts after the Snowflake course's own setup. If a statement fails, it prints that statement and the error.

## Running

```bash
uv run ai-agents-learn
```

The checker reads `.env` from the course folder. Progress is saved to `progress.txt` in the course folder.

## Interactive session

Inside the session, you use single-key commands.

**Lessons:**

| Key | Action |
| --- | --- |
| `l` | Open the lesson in your browser |
| `n` | Go to the next item |
| `p` | Go back to the previous item |
| `c` | Open the full curriculum in your browser |
| `r` | Reset progress only (start again from item 1) |
| `q` | Quit |

**Exercises:**

| Key | Action |
| --- | --- |
| `l` | Open the lesson for this exercise |
| `h` | Show hints |
| `v` | Verify your solution |
| `n` | Go to the next item (the exercise must pass first) |
| `s` | Skip this exercise if you already know it. `list` marks it skipped until it passes |
| `p` | Go back to the previous item |
| `c` | Open the full curriculum in your browser |
| `x` | Restore the exercise file to its starting scaffold |
| `r` | Reset progress only (start again from item 1) |
| `q` | Quit |

## CLI commands

```bash
uv run ai-agents-learn                 # start the interactive session
uv run ai-agents-learn --go 5          # jump to an item by position or id, then start
uv run ai-agents-learn list            # list every item and its status
uv run ai-agents-learn curriculum      # open the full curriculum in your browser
uv run ai-agents-learn quiz            # run the quiz for every stage
uv run ai-agents-learn reset-progress  # reset progress only
uv run ai-agents-learn setup           # create the Snowflake objects and data (run once)
uv run ai-agents-learn reset           # reset progress and restore every exercise file (asks first; --yes skips the question)
uv run ai-agents-learn doctor          # check that your Python version and uv are ready for the course
uv run ai-agents-learn certificate     # make a certificate once every exercise passes (--preview shows it early)
uv run ai-agents-learn lint            # for authors: check the course files for mistakes
```

## How exercises work

Each item is a lesson or an exercise. Stages 0 and 6 are lessons only. For a lesson, press `l` to read it, then `n` to move on.

From Stage 1 on, each exercise is a Python file, such as `exercises/stage1/first_call.py`. Read the lesson, write the function the file asks for, and press `v`. The check runs in two parts:

1. **A fixed check.** A pytest file runs your function with a fake client, for at most 5 minutes. It checks how you call the API: the model, `max_tokens`, the messages and how you read the reply. It never sees your key and costs nothing.
2. **One live call.** Only if every fixed test passes, the checker builds a real client from your `.env` key and calls your function once. It checks the shape of Claude's real reply, such as a non-empty answer or SQL that starts with `SELECT`.

If the fixed check fails, no API call is made. Fix the failure and press `v` again. Press `n` once every check passes.

From Stage 2 on, the live check of an exercise can make more than one call, and some also query Snowflake:

| Exercise | Live check |
| --- | --- |
| `sql_tools` | Snowflake only: one `COUNT(*)` on `RAW_ORDERS`, no Anthropic call |
| `tool_specs` | One Anthropic call, no Snowflake |
| `tool_round_trip` | Two Anthropic calls and one Snowflake query |
| `agent_loop` | A loop of usually 3 to 5 Anthropic calls, each running Claude's queries on Snowflake |
| `stop_conditions` | No live check |
| `tool_errors` | A loop of usually 3 to 5 Anthropic calls, with Snowflake queries |
| `sql_guard` | Snowflake only: opens a connection, but the `DELETE` it sends is blocked before any query runs. No Anthropic call |
| `session_guard` | Snowflake only: `USE ROLE LEARN_READER`, `USE SECONDARY ROLES NONE`, `USE WAREHOUSE LEARN_WH`, two `ALTER SESSION` settings, then a `SELECT` and a `SHOW` to read them back. No Anthropic call |
| `token_budget` | A loop of usually 2 or 3 Anthropic calls and one `COUNT(*)` on Snowflake |
| `human_approval` | No live check |
| `mcp_server` | Connects to your server in memory and lists its tools: no server process, no Snowflake, no Anthropic call |
| `mcp_client` | Starts your `mcp_server.py` as a process, which opens Snowflake: the five `prepare` settings, two read-backs and one `COUNT(*)` on `RAW_ORDERS`. No Anthropic call |
| `mcp_agent` | A loop of usually 2 or 3 Anthropic calls, with tools from your `mcp_server.py` started as a process, which runs the same settings and a `COUNT(*)` on Snowflake |
| `eval_set` | Snowflake only: `prepare`, then one `COUNT(*)` or `SUM` per case on `RAW`. No Anthropic call |
| `grade` | No live check |
| `run_evals` | The real agent answers 3 questions: 2 to 4 Anthropic calls per case, each running Claude's queries on Snowflake, plus the 3 ground-truth queries |
| `analyst_agent` | One agent run: `prepare`, one query on `INFORMATION_SCHEMA.COLUMNS`, 2 to 4 Anthropic calls and one or two queries on `RAW` |
| `analyst_eval` | Every case in your `CASES` (at least 5): its ground-truth query, then one agent run like the `analyst_agent` check, with a few more calls for a join |

The checks that touch Snowflake connect with the `[learn]` connection, or the one named in `SNOWFLAKE_CONNECTION`, and run on the warehouse in that connection. Those queries use warehouse credits from your Snowflake trial, as in the Snowflake course.

The agent checks run SQL that Claude wrote. Over `[learn]`, that SQL runs as your own login, which on a trial is an admin. If you create the optional read-only service user `LEARN_SVC`, you can point the checks at it instead. `setup` does not create `LEARN_SVC`; follow the lesson "Service users and key pairs" in the [Snowflake course](https://github.com/marks-mentorships/learn_snowflake). Then add this line to `.env` in the course folder:

```bash
SNOWFLAKE_CONNECTION=learn_svc
```

Every live check only needs `SELECT`, `DESCRIBE` and `SHOW` on `LEARN_SNOWFLAKE.RAW`, and `LEARN_READER` has what they need: `USAGE` on the `LEARN_SNOWFLAKE` database, the `RAW` schema and the `LEARN_WH` warehouse, and `SELECT` on future tables in `RAW`, which covers tables created later. After Stage 8 of the Snowflake course, `LEARN_READER` can also read `LEARN_SNOWFLAKE.WORK.CUSTOMERS_PII`, with emails masked, and `ORDERS_GOV`, where the row access policy shows it 67 rows; it stays read-only, and no AI agents check depends on either table. The `[learn_svc]` block in that lesson sets `role = "LEARN_READER"` and `warehouse = "LEARN_WH"`.

`session_guard` switches to `LEARN_READER` itself, so it passes over `[learn]` as well as `[learn_svc]`: your trial login holds `ACCOUNTADMIN`, which inherits `SYSADMIN`, which holds `LEARN_ROLE`, which holds `LEARN_READER`. It also runs `USE SECONDARY ROLES NONE`, because `USE ROLE` changes only the primary role, and your secondary roles, `ALL` by default, would still let `ACCOUNTADMIN` authorize a `DELETE` or `DROP`. `[learn_svc]` is still the safer choice for an agent, because that user has no other role to switch back to.

In Stages 7 and 8, the agent runs and the ground-truth queries use the same `prepare` as Stage 4: `LEARN_READER`, secondary roles `NONE`, `LEARN_WH`, the 30-second timeout and the query tag `learn-agent`, with every statement checked by `check_sql` first. They ask about `LEARN_SNOWFLAKE.RAW` only, and that is on purpose. The tables are loaded from `data/` and never change (100, 99 and 113 rows, and `credit_card` payments adding up to 87100), so the true answers are fixed: 99 orders, 67 completed, 13 shipped, 37 completed orders paid by credit card, and 871 dollars for card payments. A table that changed would make a correct agent look wrong. `LEARN_READER` can only read, and `schema_context` lists only the `RAW` tables, so the agent's map covers `RAW` alone. The `grade` check and the fixed checks use fakes, so they need neither Snowflake nor the API.

In Stage 5, the `mcp_client` and `mcp_agent` checks do not connect to Snowflake themselves. They start your `mcp_server.py` as a child process over stdio and pass it your environment, so the server reads `SNOWFLAKE_CONNECTION` (or falls back to `[learn]`), opens its own connection on the first tool call and runs `prepare`. Like `session_guard`, it switches to `LEARN_READER` with secondary roles `NONE` itself, so both checks pass over `[learn]` and `[learn_svc]`. The `mcp_server` check never starts a process and never touches Snowflake.

If `[learn]` uses MFA, each check that touches Snowflake opens a new connection and can ask for an MFA approval. Token caching avoids that: keep `authenticator = "username_password_mfa"` in `[learn]`, as in the `[learn]` block under [Setup](#setup). In `connections.toml`, `client_request_mfa_token = true` asks the connector to cache the MFA token. From connector version 5 it is a deprecated alias of `client_store_temporary_credential`, which is already `true` by default. Caching also needs the account setting `ALTER ACCOUNT SET ALLOW_CLIENT_MFA_CACHING = TRUE;`. Stage 0 of the Snowflake course runs it by hand, and `setup` does not, so run it yourself on a new trial ([Python connector parameters](https://docs.snowflake.com/en/developer-guide/python-connector/python-connector-api), [MFA token caching](https://docs.snowflake.com/en/user-guide/security-mfa)).

## Study with an AI tutor

If you use an AI coding agent (Claude Code, Codex, Copilot, Cursor or Gemini CLI), the course has a tutor for it. Open the agent in the course folder and type:

```
tutor me
```

- The tutor asks a few questions to see what you already know. Then it teaches with one question at a time.
- Say `I'm stuck` when an exercise does not pass. The tutor checks your file with the fixed check, which is free, and helps you find the mistake. It does not hand you the solution.
- Say `resume` next time. The tutor keeps your skill map in `tutor-state.md`, a private file that git ignores.
- Say `just tell me` if you want the answer to one question anyway.

You do not need an agent for the course. Everything works without one.

## Stages

| Stage | Topic | You build |
| --- | --- | --- |
| 0 | Working with agents | Nothing yet: lessons on agents, context, tools and MCP, safety and Cortex Code (CoCo), including automations, skills and admin settings |
| 1 | Your first Claude calls | A first call, a system prompt for SQL and structured output with a forced tool |
| 2 | Tools | `run_sql` and `describe_table` on Snowflake, their tool definitions, one tool round trip |
| 3 | The agent loop | A loop that runs until `end_turn`, stop reasons and `max_turns`, tool errors returned as results |
| 4 | Guardrails | `check_sql`, an allowlist for SQL; a read-only session with `LEARN_WH`, a 30-second timeout and the `learn-agent` query tag; a token budget; an approval step before `run_sql` |
| 5 | MCP | A Snowflake MCP server with `run_sql` and `describe_table` behind `check_sql` and a `LEARN_READER` session tagged `learn-mcp`; a stdio client; an agent whose tools come from the server; the server in Claude Code and Cursor, and the Snowflake-managed MCP server |
| 6 | Cortex Agents | Nothing: lessons on Cortex Agents (`CREATE AGENT`, Agent Studio, the run API), Snowflake CoWork (formerly Snowflake Intelligence), and MCP & tools with the AI Gateway, read-along because they need a credit card on a trial account |
| 7 | Evals | Eval cases whose true answers come from SQL, a `grade` function with a 1% tolerance, and `run_evals`, a runner that counts passes and records an agent that raises as a failed case |
| 8 | Capstone | A data analyst agent for `LEARN_SNOWFLAKE.RAW` with a schema map in its prompt, the Stage 4 guard and budget and a list of the SQL it ran, then an eval set with a join case and a pass rate (builds on Stage 4) |

## Cost

The live checks are the only part of the course that costs money, and they are paid from your Anthropic account. In Stage 1, each `v` that gets past the fixed check makes one call to `claude-haiku-5-5`.

Claude Haiku 5.5 costs $0.10 per million input tokens and $0.50 per million output tokens for prompts up to 100,000 tokens ([Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)). One check sends a few hundred tokens and gets a few hundred back. At 500 tokens each way, that is $0.00005 for input plus $0.00025 for output: about $0.0003 per check. That is well under a cent, or roughly 3,000 checks for one dollar.

A loop check in Stage 3 makes a few calls, and each call resends the whole conversation, so it uses a few thousand tokens. Say 4 calls with 6,000 input tokens between them and 1,200 output tokens (thinking included). That is 6,000 x $0.10 / 1,000,000 = $0.0006 for input plus 1,200 x $0.50 / 1,000,000 = $0.0006 for output: about $0.0012 per check, or roughly 800 checks for one dollar. The `tool_errors` check resends a wide `SHOW TABLES` result, so allow up to 10,000 input and 1,500 output tokens: $0.001 plus $0.00075, under $0.002. The Snowflake queries in Stages 2 and 3 come from your trial credits, not your Anthropic account.

In Stage 4, only `token_budget` calls Claude. It usually makes 3 calls with about 4,000 input tokens between them and 900 output tokens. That is 4,000 x $0.10 / 1,000,000 = $0.0004 for input plus 900 x $0.50 / 1,000,000 = $0.00045 for output: $0.00085, under $0.001 per check, or about 1,100 checks for one dollar. `sql_guard` and `session_guard` cost nothing on your Anthropic account, and `human_approval` has no live check. The Snowflake statements in Stage 4 come from your trial credits.

In Stage 5, only `mcp_agent` calls Claude. It usually makes 2 or 3 calls, and its tool list, which now comes from your server's docstrings, is about the size of Stage 4's. Say 3 calls with 4,000 input tokens between them and 900 output tokens: 4,000 x $0.10 / 1,000,000 = $0.0004 for input plus 900 x $0.50 / 1,000,000 = $0.00045 for output, under $0.001 per check, or about 1,100 checks for one dollar. `mcp_server` and `mcp_client` cost nothing on your Anthropic account. Each `mcp_client` and `mcp_agent` check opens one Snowflake connection through the server, which uses a few seconds of `LEARN_WH` from your trial credits.

In Stage 7, only `run_evals` calls Claude. Each case is a full agent run like the `token_budget` check: 3 calls with 4,000 input tokens between them and 900 output tokens is 4,000 x $0.10 / 1,000,000 = $0.0004 plus 900 x $0.50 / 1,000,000 = $0.00045, about $0.00085 per case. The check asks 3 questions, so about $0.00255, under $0.003, or roughly 390 runs for one dollar. `eval_set` and `grade` cost nothing on your Anthropic account, and `eval_set` uses a few seconds of `LEARN_WH`.

In Stage 8, `analyst_agent` and `analyst_eval` call Claude. One agent run is 3 calls with 5,000 input tokens between them and 900 output tokens: 5,000 x $0.10 / 1,000,000 = $0.0005 plus 900 x $0.50 / 1,000,000 = $0.00045, about $0.001 for the `analyst_agent` check. The `analyst_eval` check runs every case, each one a run like that with a few more calls for a join: six cases are about $0.006, and under $0.01 if the join cases take extra turns. Every time you change the prompt and run the set again, you pay that again; the budget in `answer` still caps each case. The queries come from your trial credits, not your Anthropic account. Stage 6 has no checks and costs nothing, and Cortex Agents themselves bill your Snowflake account if you try them.

A failing fixed check costs nothing, because no call is made. If you change `AGENT_MODEL` to a larger model, each check costs more.

## Next course

[Learn Capstone](https://github.com/marks-mentorships/learn_capstone): build one data pipeline from source to dashboard.

## License

The code is MIT licensed, see `LICENSE`. The lessons, hints, quizzes and drawings are CC BY 4.0, see `docs/CONTENT-LICENSE.md`.

## Credits

Written by Mark Pham, https://github.com/MarkPhamm. The CLI comes from the shared course engine, [learn_engine](https://github.com/marks-mentorships/learn_engine), co-written with Vu Trinh. This course moved here from the `learn-data` repository.
