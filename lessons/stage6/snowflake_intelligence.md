# Snowflake CoWork (formerly Snowflake Intelligence)

> **Before you start.** This lesson is read-along. There is no exercise and no check. On a trial account, Snowflake's AI features stay off until you add a credit card, and Snowflake CoWork is one of them. Adding a card does not end the trial. Read the Cortex Agents lesson first.

A Cortex Agent is an object with a REST API. That is enough for a program, but not for a person who wants to type a question. **Snowflake CoWork** is the chat front end. It used to be called Snowflake Intelligence. A person opens it, picks an agent and asks questions in plain English. Behind the page, the agent is the same Cortex Agent you read about in the last lesson.

## The name

Snowflake renamed Snowflake Intelligence to **Snowflake CoWork**. The SQL did not change. The object, the privileges and the default name still say `SNOWFLAKE_INTELLIGENCE`. You will see both names in the docs and in blog posts. This lesson says CoWork in the text and keeps `SNOWFLAKE_INTELLIGENCE` in the SQL. In the Snowsight AI menu, the entry is called **Snowflake CoWork**.

## What you see

Users sign in at `https://ai.snowflake.com`, choose an agent and chat. The agent plans, calls its tools and answers, in the same loop as before. There is no code to write. The page is the "host" that your `mcp_agent.py` played in Stage 5.

## Which agents appear

An administrator decides. The docs describe a CoWork object, named `SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT`. Without one, users see every agent they can access. Once the object exists, "the agent must be added to that object to be visible":

```sql
CREATE SNOWFLAKE INTELLIGENCE SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT;

ALTER SNOWFLAKE INTELLIGENCE SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT
  ADD AGENT LEARN_SNOWFLAKE.RAW.PAYMENTS_AGENT;
```

Snowflake also creates the object by itself the first time you change the settings in Snowsight. To take an agent off the list again, use `ALTER SNOWFLAKE INTELLIGENCE SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT DROP AGENT <database.schema.agent>`. It removes the agent from the list only. A plain `DROP AGENT` deletes the agent itself.

## Who can do what

| To do this | A role needs |
|---|---|
| Create the object | `CREATE SNOWFLAKE INTELLIGENCE` on the account. `ACCOUNTADMIN` has it |
| Add or remove agents | `MODIFY` on the object |
| See the agent list | `USAGE` on the object. A grant to `PUBLIC` shows it to everyone |
| Use an agent | `USAGE` on the database, schema and agent |
| Use its tools | `SELECT` on the tables, `USAGE` on the semantic view and on the Cortex Search service, and `READ` on the stage that holds cited documents |

The tool privileges matter most. CoWork runs as the person who asks. The docs say it "automatically inherits and respects all existing Snowflake data governance controls", such as row access policies and column-level security. Two people who ask the same agent the same question can get different answers if their roles see different rows.

Compare this with your hand-built agent. There, you made the safety yourself: `LEARN_READER`, secondary roles `NONE` and `check_sql`. Here, the roles and policies you already set up do that job.

![A person opens ai.snowflake.com, chooses PAYMENTS_AGENT from the list and asks a question in plain English. The list comes from the object SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT, where an agent shows only after ADD AGENT. The question goes to the same Cortex Agent, whose tools (semantic view, search service, tables) run as the person who asks, so their roles and row access policies apply and two people with the same question can see different rows.](../../images/stage6/snowflake_intelligence/chat_front_end.png)

## Hand-built or CoWork

| | Your agent | Snowflake CoWork |
|---|---|---|
| **Who uses it** | A developer, from code | Anyone with access, from a chat page |
| **Setup** | Python, a model key, tools, a loop | A semantic view, a search service, an agent and a grant |
| **Change the behavior** | Edit the code | Edit the agent instructions and tools |
| **Check the answer** | Fixed tests and evals | Ask real questions and read the answers. Read the SQL it ran |

The advice from Stage 0 still holds. An agent that chats well can still be wrong. Reconcile its numbers with a query you trust.

## Automations

CoWork can run a question on a schedule and email you the answer. **Automations** is a top-level item in the Snowsight menu, and you can also ask CoWork to set one up in a chat. Each run asks your original question again on current data, then sends a summary, key metrics and a link to the full report. You can schedule hourly, daily, weekly or monthly, never more often than once an hour.

Runs use your role and warehouse, so row access policies and masking policies still apply. Delivery needs a verified email address. Automations use the `EXECUTE AGENT TASK` privilege, which is granted to `PUBLIC` by default, and each run is billed as a normal task. An administrator who wants them off for everyone revokes that privilege from `PUBLIC`. The Stage 0 lesson on CoCo shows the statement.

## Admin settings

An administrator changes how CoWork looks and who can reach it. In Snowsight, the **AI** menu has a **CoWork Admin** entry, labelled preview. The docs describe the settings under **Agents** (the **Agent Studio** page in the AI menu), then **Open settings**, in the CoWork section. They let you set:

- The display name that users see.
- A welcome message for when they first open it.
- A color theme, including a custom primary color.
- A full-length logo, a compact logo and a browser tab icon.

Select **Save**. The first time you change a setting, Snowsight creates the `SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT` object for you, if it does not exist. Only one such object can exist per account.

Other controls are SQL. To restrict a user to CoWork, set the allowed interfaces on that user. To limit who can use agents, revoke `CORTEX_USER` from `PUBLIC` and grant `CORTEX_AGENT_USER` to chosen roles:

```sql
ALTER USER <user_name> SET ALLOWED_INTERFACES = (SNOWFLAKE_INTELLIGENCE);
```

The docs also cover private connectivity and redirecting sign-in to your identity provider. The CoWork docs do not use the name CoWork Admin yet, so this lesson sticks to the settings above.

## Access and cost

- It uses the same Cortex access as agents: the `SNOWFLAKE.CORTEX_USER` or `SNOWFLAKE.CORTEX_AGENT_USER` database role. `CORTEX_USER` is granted to `PUBLIC` by default.
- Usage is billed to your Snowflake account as Cortex consumption.
- On a trial account, AI features, which include this one, stay off until you add a credit card. The card does not end the trial. Serverless AI features use free credits.

This course does not grade CoWork. If you want to try it, add a card, build a semantic view over `LEARN_SNOWFLAKE.RAW` and follow the docs below. Your hand-built agent from Stages 3 to 5 stays the better way to see every step.

## Docs

- [Overview of Snowflake CoWork](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-intelligence)
- [User access and settings for agents](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-cowork/deploy-agents)
- [Getting started with Snowflake CoWork](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-cowork/getting-started)
- [Trial accounts](https://docs.snowflake.com/en/user-guide/admin-trial-account)
- [Snowflake CoWork automations](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-cowork/automations)
