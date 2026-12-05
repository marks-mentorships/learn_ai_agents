"""Exercise: structured output with a forced tool.

TASK 1: finish RECORD_QUESTION. Add three properties to input_schema and list all
three in `required`:
- metric: a string, what to measure
- table: a string, the Snowflake table name in upper case, such as RAW_ORDERS
- filters: an array of strings, conditions on rows (empty if none)

TASK 2: write parse_question(client, question).
- Make exactly one call to client.messages.create(...).
- model: os.environ.get("AGENT_MODEL", "claude-haiku-5-5"), read inside the function.
- max_tokens: 512
- tools: [RECORD_QUESTION]
- tool_choice: {"type": "tool", "name": "record_question"}
- messages: a list with one message, {"role": "user", "content": question}
- Return the `input` of the tool_use block in the reply. It is already a dict.

Lesson: lessons/stage1/structured_output.html
"""

import os

RECORD_QUESTION = {
    "name": "record_question",
    "description": "Record the parts of a data question about a Snowflake table.",
    "input_schema": {
        "type": "object",
        "properties": {
            # TODO: add metric, table and filters
        },
        "required": [],  # TODO: list the three keys
    },
}


def parse_question(client, question: str) -> dict:
    # TODO: force the record_question tool and return the tool block's input
    raise NotImplementedError("Write parse_question(): force record_question, then return the tool block's input.")
