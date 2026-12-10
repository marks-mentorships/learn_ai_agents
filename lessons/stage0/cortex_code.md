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

## Automations

An **automation** turns a prompt into a run that repeats on a schedule. Each run happens in a Snowflake-managed sandbox, even when your browser or terminal is closed. Each run leaves a thread you can open to read the messages, tool calls and final answer.

In Snowsight, select **Automations** in the left menu. Select **Create automation**, start from a template or from scratch, then give it a title, an instruction, a model, a frequency, a time and a time zone. Automations you make in the CLI, in Snowsight or in CoCo Desktop are the same objects, so you can manage them from any of them.

Behind the page, each automation is an `AGENT TASK` object in your personal database, in the `USER$.PUBLIC` schema. It needs no warehouse. A run uses your default role, not the role you had active when you created it.

| | |
|---|---|
| Schedule | Fixed times only, and no more often than once an hour. There are no event triggers. |
| Privilege | `EXECUTE AGENT TASK` on the account, through a role. It is granted to `PUBLIC` by default. |
| Approvals | Interactive approval prompts are off, so a run can use its tools without asking you. |
| History | Threads and run history are kept for two months. |
| Cost | Normal task billing, plus CoCo tokens for each run. |

Because nobody approves each step, give an automation a prompt that only reads, and a default role that cannot write.

Snowflake CoWork has automations too. They send a scheduled report by email: each run asks your question again on current data. Both kinds use the same `EXECUTE AGENT TASK` privilege.

An administrator can switch automations off for most users:

```sql
REVOKE EXECUTE AGENT TASK ON ACCOUNT FROM ROLE PUBLIC;
GRANT EXECUTE AGENT TASK ON ACCOUNT TO ROLE automation_user;
```

This is read-along. The course does not run it. The first line stops everyone but the roles you name in the second from creating or running automations.

![A CoCo automation: a prompt with a schedule of daily at 9am becomes an AGENT TASK in USER$.PUBLIC. Each run happens in a Snowflake sandbox as your default role and leaves a thread. Next to it, the Skills and plugins page in Snowsight lists skills, which CoCo in Snowsight runs, and plugins, which it does not.](../../images/stage0/cortex_code/automations_skills.png)

## Skills and plugins

A **skill** is a packaged set of instructions that gives CoCo a specialized ability. In Snowsight you run a skill by typing `/` in the message box. Snowflake ships built-in skills, and you can add your own. A skill needs an active warehouse, because it runs queries on it.

In Snowsight, **AI** then **Skills and plugins** is the catalog. Someone with the right privileges can browse the skills, change who has access, change the owner or delete one. You can share a skill with a link. Pasting the link into the message box installs it. Sharing is rolling out in stages, so it may not be on in your account yet.

The catalog lists **skills and plugins**, but CoCo in Snowsight runs skills only. You cannot install or use a plugin in the Snowsight chat.

A skill is like the rules file from the context lesson, with a name you can call. Read a shared skill before you install it, as you would read any script someone sent you.

## Same habits as any agent

- **Rules file.** CoCo reads an `AGENTS.md` file at the root of a workspace or project, like the one in the context lesson.
- **MCP.** The CLI can call tools from MCP servers you add.
- **Limits.** In Snowsight you can narrow a chat to read-only access. Give it a role that cannot write production.
- **Check the output.** Read the diff and reconcile the numbers, the same as with any other agent.

## Access and cost

- A role needs the `SNOWFLAKE.CORTEX_USER` or `SNOWFLAKE.CORTEX_AGENT_USER` database role. `CORTEX_USER` is granted to `PUBLIC` by default.
- Until a pending Snowflake change reaches your account, CoCo in Snowsight also needs `SNOWFLAKE.COPILOT_USER`. It is granted to `PUBLIC` by default too.
- On a trial account, AI features stay off until you add a credit card. Adding a card does not end the trial.
- CoCo in Snowsight is not available in the Azure East US (Virginia) region, even with cross-region inference on.
- The CLI does not work on a standard trial account. See "The CLI needs its own trial" below.
- CoCo is billed by tokens. Queries it runs on a warehouse are billed as normal compute.

## Admin settings (CoCo Admin)

An account administrator turns CoCo on from **AI**, then **CoCo Admin**. The page is in preview. Only `ACCOUNTADMIN` can see it, with one exception: a role that has `CREATE AGENT` on the `CORTEX_CODE.CONFIG` schema can manage profiles. Before CoCo is on, the page shows an **Enable CoCo** button. It walks through three settings:

| Setting | What it decides |
|---|---|
| Cross-region inference | Where Cortex may process requests. The account parameter is `CORTEX_ENABLED_CROSS_REGION`. `DISABLED` keeps requests in the account's home region. The dialog does not offer it: set `DISABLED` with `ALTER ACCOUNT`. |
| User and role access | Who gets the `CORTEX_AGENT_USER` database role (CoCo and Cortex Agents only) or the `CORTEX_USER` database role (all Cortex AI features). |
| Model access | All models, or only the ones you pick. |

After CoCo is on, the page has three tabs: Overview (status and usage), Access (the three settings above) and Profiles (a default model, skills and instructions for a team).

Credit limits are separate. Each CoCo surface has its own daily limit per user, over a rolling 24 hours. A limit of `0` blocks the surface, and `-1` means no limit:

```sql
ALTER ACCOUNT SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 20;
ALTER USER jsmith SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 10;
```

Again, read-along. A setting on one user overrides the account setting for that user.

## The CLI needs its own trial

The docs say the CoCo CLI "is not available on standard Snowflake trial accounts", such as one you create at trial.snowflake.com. To use it you need a paid account, or the separate CoCo CLI trial, which you sign up for on its own. Adding a card to a standard trial does not change that.

This course does not grade CoCo. Try it on your own once your account has a card. From Stage 1 on, you build a smaller agent yourself, so you can see every step it takes.

## Docs

- [CoCo automations](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-automations)
- [Snowflake CoWork automations](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-cowork/automations)
- [Skills and plugins in CoCo on Snowsight](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-snowsight/skills-and-plugins)
- [Enable and manage CoCo for your account](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-admin)
- [Daily credit usage limits for CoCo](https://docs.snowflake.com/en/user-guide/cortex-code/credit-usage-limit)
- [CoCo CLI](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code-cli)
- [Trial accounts](https://docs.snowflake.com/en/user-guide/admin-trial-account)
