# Tools and MCP

Agents act through **tools**. The **Model Context Protocol (MCP)** is a standard way to plug tools into any agent.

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
