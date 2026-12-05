# Tools and MCP

Agents act through **tools**. The **Model Context Protocol (MCP)** is a standard way to plug tools into any agent.

![The agent asks the dbt MCP server for a tool call, the server runs it against the dbt project, and the result comes back into the agent's context.](../../images/stage0/tools_mcp/tool_round_trip.png)

## Useful MCP servers for data work

| Server | Lets the agent |
|---|---|
| dbt MCP | List models, read lineage, compile and run dbt, query the Semantic Layer. |
| Snowflake MCP | Run SQL, describe tables, use Cortex Search. |
| GitHub, Linear, Slack | Read issues and pull requests, post updates. |

## Example config

```json
{
  "mcpServers": {
    "dbt": {
      "command": "uvx",
      "args": ["dbt-mcp"],
      "env": { "DBT_PROJECT_DIR": "/path/to/project" }
    }
  }
}
```

Give tools the smallest access that works: a read-only Snowflake role for exploring, a dev target for building.
