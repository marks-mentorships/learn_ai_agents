"""Exercise: describe the tools to Claude.

TASK 1: finish TOOLS, the two tool definitions Claude will see.
- run_sql: input_schema has one string property `sql`, listed in `required`.
  Its description says when to use it: for read-only SELECT queries, with fully
  qualified table names such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS.
- describe_table: input_schema has one string property `table`, listed in
  `required`. Its description says when to use it: to get column names and types
  before writing SQL.
Each input_schema keeps "type": "object".

TASK 2: write pick_tool(client, question).
- Make exactly one call to client.messages.create(...).
- model: os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside the function.
- max_tokens: 512
- tools: TOOLS
- tool_choice: {"type": "any"}  (Claude must call a tool, but picks which one)
- messages: a list with one message, {"role": "user", "content": question}
- Return {"name": block.name, "input": block.input} of the first tool_use block.

Lesson: lessons/stage2/tool_schemas.html
"""

import os

TOOLS = [
    {
        "name": "run_sql",
        "description": "",  # TODO: when should Claude use this tool?
        "input_schema": {
            "type": "object",
            "properties": {
                # TODO: add sql
            },
            "required": [],  # TODO
        },
    },
    {
        "name": "describe_table",
        "description": "",  # TODO: when should Claude use this tool?
        "input_schema": {
            "type": "object",
            "properties": {
                # TODO: add table
            },
            "required": [],  # TODO
        },
    },
]


def pick_tool(client, question: str) -> dict:
    # TODO: one call with tools=TOOLS and tool_choice={"type": "any"}, then return the tool_use block's name and input
    raise NotImplementedError("Write pick_tool(): call with TOOLS and tool_choice any, then return the tool_use block's name and input.")
