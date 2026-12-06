# MCP in Claude Code, Cursor and Snowflake

Your `mcp_server.py` speaks MCP over stdio, so any MCP host can start it. This lesson plugs it into two hosts you may already use, then into your own agent loop, and compares it with the MCP server Snowflake runs for you.

## Load your server in Claude Code

Claude Code reads stdio servers from a `.mcp.json` file at the root of a project: "Check `.mcp.json` into version control so everyone on your team gets the same MCP tools and services" ([Claude Code MCP](https://code.claude.com/docs/en/mcp)). Put this one in the `ai-agents` folder, with your own path:

```json
{
  "mcpServers": {
    "learn-snowflake": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--directory", "/path/to/learn-data/ai-agents", "python", "exercises/stage5/mcp_server.py"],
      "env": {"SNOWFLAKE_CONNECTION": "learn_svc"}
    }
  }
}
```

`uv run --directory` runs the server with the course's virtual environment, from the course folder, so `mcp` and `snowflake-connector-python` are there. Or add the same server from the terminal; everything after `--` is the command that starts it:

```bash
claude mcp add --env SNOWFLAKE_CONNECTION=learn_svc --transport stdio --scope project learn-snowflake \
  -- uv run --directory /path/to/learn-data/ai-agents python exercises/stage5/mcp_server.py
```

The docs note that `--env` must not sit right before the server name, which is why `--transport stdio` comes between them. Claude Code "prompts for approval in interactive sessions before using project-scoped servers from `.mcp.json` files", so the first time you run `claude` in the folder it asks you. After that, `/mcp` lists `learn-snowflake` and its two tools, and asking "how many rows are in RAW_ORDERS?" calls `run_sql`.

## Load your server in Cursor

Cursor reads the same `mcpServers` shape from `.cursor/mcp.json` in a project, or `~/.cursor/mcp.json` for every project ([Cursor MCP](https://cursor.com/docs/context/mcp)). It also expands `${workspaceFolder}`, the folder that holds `.cursor/mcp.json`, so a project file needs no absolute path. With the `learn-data` repository open:

```json
{
  "mcpServers": {
    "learn-snowflake": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--directory", "${workspaceFolder}/ai-agents", "python", "exercises/stage5/mcp_server.py"],
      "env": {"SNOWFLAKE_CONNECTION": "learn_svc"}
    }
  }
}
```

The server then shows up in Cursor's MCP settings, and the agent asks before it runs a tool unless you allow it.

### No secrets in the config

Neither file holds a password, key or token. `SNOWFLAKE_CONNECTION` is only a name: the server looks up `[learn_svc]` in `~/.snowflake/connections.toml`, where the key-pair settings from the Snowflake course already live, outside any repository. `learn_svc` is the better choice for a server that runs unattended: the service user holds only `LEARN_READER`, so the role cannot be switched to anything stronger. If a server you use does need a secret, both hosts can read it from your environment instead of the file: Claude Code expands `${VAR}` in `.mcp.json`, and Cursor expands `${env:NAME}`.

## Your own agent as a host

Claude Code and Cursor each do the same three things with a server's tools, and in `mcp_agent.py` you do them yourself:

1. **List and convert.** `session.list_tools()` returns MCP tools. The Messages API wants Anthropic tools. The fields line up one to one:

    | MCP tool (Python) | On the wire | Anthropic tool |
    |---|---|---|
    | `tool.name` | `name` | `name` |
    | `tool.description` | `description` | `description` |
    | `tool.input_schema` | `inputSchema` | `input_schema` |

    Both use JSON Schema for the input, so the schema passes through unchanged. That is the whole conversion: the descriptions you wrote as docstrings in `mcp_server.py` are now what Claude reads.

2. **Send every `tool_use` to the server.** Where Stage 3's `run_tool` called a Python function, yours awaits `session.call_tool(block.name, block.input)` and puts the text of the result in a `tool_result`.

3. **Map errors.** When `result.is_error` is True, the `tool_result` gets `"is_error": True`. Your server already turned a blocked query, a Snowflake error or an unknown tool name into an error result with a readable message, so there is nothing to catch: Stage 3's error handling moved into the server.

Open one session and keep it for the whole run. Each new session starts a new server process, and each process opens its own Snowflake connection and runs `prepare` again; one session means one process, one connection and one set of session settings for every turn.

The loop itself is Stage 3's: `max_tokens=1024`, `system=SYSTEM`, the tools from the server, the reply appended unchanged, all of a turn's results in one user message, and `max_turns` as the stop.

![open_session(DEFAULT_SERVER) runs once per run, so there is one process and one connection. session.list_tools() returns the MCP tools, and to_anthropic_tool maps tool.name to "name", tool.description to "description" and tool.input_schema to "input_schema". Those tools go to client.messages.create with max_tokens=1024. On tool_use, run_tool awaits session.call_tool(block.name, block.input) and builds a tool_result with "is_error": True when result.is_error is set, for the next turn. On end_turn the run returns {"answer": "RAW_ORDERS has 99 rows.", "turns": 2, "stop": "end_turn"}, or "max_turns" after max_turns = 8 calls.](../../images/stage5/mcp_agent/mcp_tools_loop.png)

## The Snowflake-managed MCP server

Snowflake also runs MCP servers for you. The docs call it the **Snowflake-managed MCP server**: it "lets AI agents securely retrieve data from Snowflake accounts without needing to deploy separate infrastructure" ([Snowflake-managed MCP server](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp)). You create it as an object with SQL and list its tools in a YAML specification:

```sql
CREATE MCP SERVER LEARN_SNOWFLAKE.WORK.SQL_MCP
  FROM SPECIFICATION $$
  tools:
    - title: "SQL Execution Tool"
      name: "sql_exec_tool"
      type: "SYSTEM_EXECUTE_SQL"
      description: "Run read-only SQL on LEARN_SNOWFLAKE."
      config:
        read_only: true
        query_timeout: 30
  $$;
```

This course does not ask you to create one; the example only shows the shape. The tool types are Cortex Agents (`CORTEX_AGENT_RUN`), Cortex Search (`CORTEX_SEARCH_SERVICE_QUERY`), Cortex Analyst (`CORTEX_ANALYST_MESSAGE`), a coding agent, SQL execution (`SYSTEM_EXECUTE_SQL`) and UDFs or procedures (`GENERIC`). Clients connect over Streamable HTTP to `https://<account_url>/api/v2/databases/<database>/schemas/<schema>/mcp-servers/<name>`, signing in with Snowflake OAuth or sending a programmatic access token.

It is a Cortex feature even for plain SQL: "The SQL execution tool runs through the Cortex Agents API", so the role needs `USAGE` on the server and the `SNOWFLAKE.CORTEX_USER` or `SNOWFLAKE.CORTEX_AGENT_USER` database role, plus the usual privileges on the tables. The docs list no trial restriction, but they do list limits: MCP revision `2025-11-25`, tools only, at most 50 tools per server, responses truncated at 250 KB, and Cortex Agents rate limits for agent tools.

| | Your `mcp_server.py` | Snowflake-managed MCP server |
|---|---|---|
| Runs | On your machine, as a child process of the host | Inside Snowflake |
| Transport | stdio | Streamable HTTP |
| Sign-in | Your `connections.toml` entry | Snowflake OAuth or a programmatic access token |
| Read-only by | `check_sql` plus `LEARN_READER` with secondary roles `NONE` | `read_only: true` plus the caller's role |
| Tools | Anything you write in Python | The six tool types above |
| Needs | The `mcp` package | Cortex database roles and an OAuth integration or a token with a network policy |
| Who can use it | Hosts on your machine | Any MCP client that can reach your account and sign in |

![Claude Code (.mcp.json), Cursor (.cursor/mcp.json) and mcp_agent.py (open_session()) each start the same mcp_server.py over stdio with SNOWFLAKE_CONNECTION=learn_svc; it runs check_sql on every call and queries LEARN_SNOWFLAKE.RAW as LEARN_READER with secondary roles NONE. Below, any MCP client (Claude, ChatGPT, Cursor) reaches the Snowflake-managed server LEARN_SNOWFLAKE.WORK.SQL_MCP over Streamable HTTP with OAuth or a token, at https://<account_url>/api/v2/databases/<database>/schemas/<schema>/mcp-servers/<name>; its sql_exec_tool is SYSTEM_EXECUTE_SQL with read_only: true and query_timeout: 30, and runs with the caller's role. The server enforces, the host asks.](../../images/stage5/mcp_snowflake/two_servers.png)

The hand-built server is the right way to learn, and to add tools Snowflake does not offer. The managed one is the right way to share Snowflake with Claude, ChatGPT or Cursor across a team, because there is nothing to install or keep running and access is granted with roles.

## Safety: the server enforces, the host asks

The same rule holds for both servers. A host may show a confirmation before each tool call, and that helps, but it is the host's choice and it can be switched off. Whatever must always hold belongs in the server and in Snowflake:

- **The guard is in the server.** Your `run_sql` and `describe_table` run `check_sql` on every call, from every host. Snowflake's `read_only: true` does the same job for its SQL tool.
- **The role is the wall.** Your server runs as `LEARN_READER` with secondary roles `NONE`. Snowflake's server runs "with the caller's role", and the docs recommend leaving OAuth secondary roles off and keeping each tool's role least-privileged.
- **Hints are not controls.** MCP tools can carry annotations such as `readOnlyHint`. The docs say plainly that "tool annotations are client-facing hints, not security controls".
- **Results leave Snowflake.** Whatever a tool returns goes to the host and, through it, to the model provider. A tool should return only what you are willing to send there.
- **Check servers you did not write.** A server's tool descriptions go straight into the model's context. Snowflake warns that unverified servers can lead to "tool poisoning or tool shadowing", where a description steers the model or a tool hides behind another's name.

## What the check costs

The `mcp_agent` live check asks how many rows are in `RAW_ORDERS`. It usually takes 2 or 3 calls: one `run_sql`, sometimes a `describe_table` first, then the answer. The tool list now comes from your server, with its docstrings as descriptions, so it is about the same size as Stage 4's `TOOLS`. Say 3 calls with 4,000 input tokens between them and 900 output tokens, thinking included. At the Claude Haiku 5.5 prices in the course README ($0.10 per million input tokens, $0.50 per million output tokens), that is 4,000 x $0.10 / 1,000,000 = $0.0004 for input plus 900 x $0.50 / 1,000,000 = $0.00045 for output: under $0.001 per live check, or about 1,100 checks for one dollar. Each run also starts your server, which opens one Snowflake connection, runs `prepare` and the `COUNT(*)`: a few seconds of `LEARN_WH` from your trial credits.

## Common pitfalls

- **One session per tool call.** Opening a session inside the loop starts a new server and a new Snowflake connection every turn. Open it once around the loop.
- **Dropping `is_error`.** A blocked query sent back as a normal result looks like data to Claude. Copy the flag across.
- **Reading `tool.inputSchema` in Python.** The Python attribute is `input_schema`; `inputSchema` is the JSON name.
- **Putting a secret in `.mcp.json`.** The file is meant to be committed. Use a connection name, or `${VAR}` / `${env:NAME}` for anything secret.
- **Trusting the host's prompt.** Approval in the host is a convenience. The guard in the server and the role in Snowflake are the controls.

## Walkthrough

1. Open `exercises/stage5/mcp_agent.py`. `SYSTEM`, `DEFAULT_SERVER` (your `mcp_server.py`, next to this file) and `open_session` are ready-made. Write `to_anthropic_tool`, then `run_tool`, then `run_agent`. Press `v`. The fixed check swaps `open_session` for a small server connected in memory and checks the tool conversion, the error mapping, one session per run and the Stage 3 loop rules.
2. The live check calls Claude and starts your real server, which opens Snowflake. If it fails with a Snowflake error, finish `mcp_server` and `mcp_client` first. If the answer has no 99 in it, Claude worded it differently; press `v` again.
3. Optional: add the `.mcp.json` or `.cursor/mcp.json` block above, open Claude Code or Cursor, and ask the same question. Then look for `QUERY_TAG = 'learn-mcp'` in query history to see what the host ran.
