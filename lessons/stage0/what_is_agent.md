# What is an AI agent?

A chat model answers a message. An **agent** is a model in a loop. It reads your goal, calls tools (read a file, run a command, query a database), looks at the result, and decides the next step. It stops when the task is done.

```
goal -> think -> call a tool -> read the result -> think -> ... -> answer
```

![An agent takes a goal, then thinks, calls a tool and reads the result in a loop until it can give the answer.](../../images/stage0/what_is_agent/agent_loop.png)

## Examples you can use today

- **IDE agents:** Cursor, Claude Code, Codex. They edit your repo and run your commands.
- **Warehouse agents:** Snowflake Cortex, Databricks Genie. They answer questions over your tables.

## What they are good and bad at

Good: boilerplate, YAML, refactors, first drafts of SQL, explaining unfamiliar code.

Bad: knowing your business rules, knowing which table is the trusted one, and noticing that a number is wrong. Those are still your job.
