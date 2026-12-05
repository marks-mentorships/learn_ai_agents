# Cortex Code in Snowflake

Cortex Code is Snowflake's own coding agent. Snowflake's docs now call it **CoCo**. It works inside your Snowflake account and knows about roles, privileges, schemas and SQL.

It follows the same loop as every agent in this stage. It reads your request, makes a plan, runs the steps and keeps the context of the session.

![CoCo runs in your Snowflake account as your active role from four places: the Snowsight side panel, CoCo mode, CoCo Desktop and the cortex CLI, which uses the learn connection.](../../images/stage0/cortex_code/cortex_code.png)

## Where you use it

| Place | What it is good for |
|---|---|
| Snowsight side panel | Ask a question next to the page you are on. In a workspace it sees the open SQL file or notebook. |
| CoCo mode in Snowsight | Longer tasks, such as refactoring a dbt project. Each session runs in Snowflake in its own sandbox. |
| CoCo CLI (`cortex`) | A terminal agent on your own computer. It can read and write local files, run `bash` and `git`, and run SQL. |
| CoCo Desktop | A desktop app for macOS and Windows with the same agent. |

## In Snowsight

Open a workspace and select the CoCo icon at the bottom right. Type `@` to add a table, schema or view as context. For code changes, CoCo shows a diff view with the insertions and deletions. You review the diff and then apply it.

CoCo runs as your active role. If it gets a permissions error, switch to a role that has the privileges, or ask CoCo to use that role.

## In the terminal

The CLI uses the same `~/.snowflake/connections.toml` file as the `snow` command. The `learn` connection from the Snowflake course works:

```bash
curl -LsS https://ai.snowflake.com/static/cc-scripts/install.sh | sh
cortex
```

The first run asks you to pick a connection. Then you type requests in plain English, such as "find tables with PII tags". In plan mode it asks you to confirm each action.

## Same habits as any agent

- **Rules file.** CoCo reads an `AGENTS.md` file at the root of a workspace or project, like the one in the context lesson.
- **MCP.** The CLI can call tools from MCP servers you add.
- **Limits.** In Snowsight you can narrow a chat to read-only access. Give it a role that cannot write production.
- **Check the output.** Read the diff and reconcile the numbers, the same as with any other agent.

## Access and cost

- A role needs the `SNOWFLAKE.CORTEX_USER` or `SNOWFLAKE.CORTEX_AGENT_USER` database role. `CORTEX_USER` is granted to `PUBLIC` by default.
- Until a pending Snowflake change reaches your account, CoCo in Snowsight also needs `SNOWFLAKE.COPILOT_USER`. It is granted to `PUBLIC` by default too.
- On a trial account, AI features stay off until you add a credit card. Adding a card does not end the trial.
- The CLI does not work on a standard trial account. It needs a paid account or the separate CoCo trial.
- CoCo is billed by tokens. Queries it runs on a warehouse are billed as normal compute.

This course does not grade CoCo. Try it on your own once your account has a card. From Stage 1 on, you build a smaller agent yourself, so you can see every step it takes.
