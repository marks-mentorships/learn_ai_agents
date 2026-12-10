# MCP & tools and AI Gateway

> **Before you start.** This lesson is read-along. There is no exercise and no check, and the course never connects to these features for you. On a trial account, Snowflake's AI features stay off until you add a credit card. Adding a card does not end the trial. Read the Tools and MCP lesson from Stage 0 and the Cortex Agents lesson first.

In Stage 0 you learned that MCP lets an agent call tools on a server. Snowflake uses MCP in two directions, and the names are easy to mix up. This lesson separates them, then covers the AI Gateway that governs Cortex AI access.

## Two directions

| | Snowflake-managed MCP server | MCP & tools page |
|---|---|---|
| **Direction** | Into Snowflake. An outside client, such as Claude or Cursor, calls tools that run on your data | Out of Snowflake. Your AI clients reach third-party business tools, such as GitHub or Slack |
| **Made with** | `CREATE MCP SERVER` | A page in Snowsight: **AI**, then **MCP & tools** |
| **Who sets it up** | A role with the privileges to create the object | An administrator who enables each server |
| **Governed by** | Grants on the server and on each tool | Which servers are enabled, and which tools each one exposes |

The docs say it plainly: to put the data in your account in front of an AI client, use the Snowflake-managed MCP server. The MCP & tools page connects your clients outward.

![Two arrows through Snowflake. On the left, an outside client such as Claude or Cursor calls a Snowflake-managed MCP server, created with CREATE MCP SERVER, which exposes a Cortex Agent over LEARN_SNOWFLAKE tables; the role needs GRANT USAGE ON MCP SERVER and privileges on each tool. On the right, CoCo and Cortex Agents go out through the AI Gateway MCP and tools page to third-party servers such as GitHub and Slack. The AI Gateway named SNOWFLAKE sits underneath: USAGE lets a role send requests, MONITOR lets it read usage and all traces.](../../images/stage6/mcp_tools_ai_gateway/two_directions.png)

## The Snowflake-managed MCP server

The server is an object in a schema. You write a specification that lists its tools. The names below are made up. The course does not create an agent, so you cannot run this as it is:

```sql
CREATE MCP SERVER LEARN_SNOWFLAKE.WORK.PAYMENTS_MCP
  FROM SPECIFICATION
  $$
  tools:
    - title: "Payments agent"
      name: "payments_agent"
      type: "CORTEX_AGENT_RUN"
      identifier: "LEARN_SNOWFLAKE.RAW.PAYMENTS_AGENT"
      description: "Use this agent for questions about orders and payments."
  $$;

GRANT USAGE ON MCP SERVER LEARN_SNOWFLAKE.WORK.PAYMENTS_MCP TO ROLE mcp_access_role;
```

A tool has a `type`. The docs list these:

| Type | What the client can do |
|---|---|
| `CORTEX_AGENT_RUN` | Ask a Cortex Agent |
| `CORTEX_ANALYST_MESSAGE` | Ask Cortex Analyst, over semantic views |
| `CORTEX_SEARCH_SERVICE_QUERY` | Search a Cortex Search service |
| `SYSTEM_EXECUTE_SQL` | Run SQL |
| `CODING_AGENT` | Use a coding agent with no stored agent object |
| `GENERIC` | Call a UDF or a stored procedure |

Two rules to remember:

- **Access to the server is not access to its tools.** The docs say "Access to the MCP Server does not give access to the tools." You grant privileges on each tool as well.
- **Do not expose `SYSTEM_EXECUTE_SQL` next to an agent.** A client could then skip the agent and its governance, and run SQL itself. For business data, the docs recommend exposing one Cortex Agent as the only tool.

A client reaches the server at `https://<account_url>/api/v2/databases/{database}/schemas/{schema}/mcp-servers/{name}`. Use hyphens, not underscores, in the account host name, because MCP clients have trouble with underscores. Snowflake OAuth is the default sign-in. For a script that cannot use OAuth, the docs describe a programmatic access token sent as a bearer token. Give a token the least privileged role that works, the same habit as in Stage 0.

## The MCP & tools page

In Snowsight, select **AI**, then **MCP & tools**. The docs and the release note call this part of the AI Gateway "Tools" and give the path as AI Gateway, then MCP & Tools. An administrator uses it to:

- Enable servers from a catalog of third-party MCP servers. The release note names Atlassian, GitHub, Google Workspace, Salesforce, Slack and Snowflake.
- Add a custom server by its URL.
- Limit which tools each server exposes.

Users then connect to an enabled server and sign in to the third-party service once. That one authorization works across the places that use Tools. The docs name CoCo Desktop, the CoCo CLI, Claude and Cursor as clients. Using Tools in CoCo in Snowsight and in Cortex Agents, which includes Snowflake CoWork, is in public preview. The docs say the rest of Tools is generally available.

Who can administer it: the release note said only `ACCOUNTADMIN`. The Tools docs now say a role with the `SNOWFLAKE$OPS.MCP$ADMIN` database role can do it, and you can grant that role to a role other than `ACCOUNTADMIN`.

Compare this with Stage 5. There you wrote `mcp_agent.py` and chose the servers it started. Here an administrator chooses, once, for everyone. The risk is the same one the docs warn about: a third-party server can be wrong or hostile, so check each server and every tool before you enable it.

## AI Gateway

The **AI Gateway** is where Snowflake governs how AI clients reach Cortex models. The docs say it gives platform teams one place to manage model access, attribute spend and review AI activity. In Snowsight, select **Horizon Catalog**, then **AI Gateway**. Every account has one gateway, named `SNOWFLAKE`, created for you. Read-only commands show it:

```sql
SHOW AI GATEWAYS;
DESCRIBE AI GATEWAY SNOWFLAKE;
```

`SHOW AI GATEWAYS` also lists the endpoint. Use that endpoint instead of building the URL yourself, because private connectivity uses a different host.

| Concern | What the gateway does |
|---|---|
| **Access** | `USAGE` lets a role send inference requests. It is granted to `PUBLIC` by default. `USAGE` does not give access to models: a user still needs the model privileges |
| **Review** | `MONITOR` lets a role query usage data and read every user's traces. Without it, a role sees only its own traces |
| **Spend** | Cost management attributes spend to teams and users. You can add budgets and per-user quotas. Inference is billed in AI Credits per token, at each model's rate |
| **Traces** | Each request records models called, timing, token counts and errors. Prompt and response text is saved only if payload capture is on in the specification |

An administrator changes access with ordinary grants:

```sql
GRANT USAGE ON AI GATEWAY SNOWFLAKE TO ROLE my_role;
GRANT MONITOR ON AI GATEWAY SNOWFLAKE TO ROLE cost_admin;
REVOKE USAGE ON AI GATEWAY SNOWFLAKE FROM ROLE my_role;
```

These are read-along. A person who reviews cost does not need to send requests, so `MONITOR` can go to a finance role that has no `USAGE`. Trace analytics, the charts of usage, errors, tool calls and sessions, is in preview.

## Where this fits

With a hand-built agent, you decide what to log. With Cortex AI in Snowflake, the account owner gets one view across clients: who used which model, how much it cost and what the traces say. That is the same governance idea as the roles and policies in the Snowflake CoWork lesson.

## Access and cost

- Each tool you expose has its own privileges. The grants on the server and the gateway are only part of the access.
- Gateway inference is billed per token, in AI Credits.
- On a trial account, AI features stay off until you add a credit card. The docs for the gateway do not list other trial limits.

This course does not grade these features. If you try them, use a role with the smallest access that works, and read the docs below first.

## Docs

- [Snowflake-managed MCP server](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp)
- [Tools for Cortex AI Gateway (release note, Oct 19, 2026)](https://docs.snowflake.com/en/release-notes/2026/other/2026-10-19-cortex-ai-gateway-tools)
- [Tools in Cortex AI Gateway](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-ai-gateway/tools)
- [Cortex AI Gateway](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-ai-gateway)
- [Trial accounts](https://docs.snowflake.com/en/user-guide/admin-trial-account)
