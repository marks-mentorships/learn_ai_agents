## Hint 1

First finish the schema. Each property is a small dict with a `type` and a `description`. `filters` is a list, so its type is `array` with `"items": {"type": "string"}`. Then list all three names in `required`.

Then the call. It is the same call as before, plus `tools` and `tool_choice`.

## Hint 2

The two new arguments:

```python
tools=[RECORD_QUESTION],
tool_choice={"type": "tool", "name": "record_question"},
```

The reply holds a block with `type == "tool_use"`. Its `.input` is the dict you return. Find it by type:

```python
block = next(b for b in reply.content if b.type == "tool_use")
```

## Hint 3

The full file below `import os`:

```python
RECORD_QUESTION = {
    "name": "record_question",
    "description": "Record the parts of a data question about a Snowflake table.",
    "input_schema": {
        "type": "object",
        "properties": {
            "metric": {"type": "string", "description": "What to measure, such as count of orders."},
            "table": {"type": "string", "description": "The Snowflake table name in upper case, such as RAW_ORDERS."},
            "filters": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Conditions on rows, such as status = 'completed'. Empty if none.",
            },
        },
        "required": ["metric", "table", "filters"],
    },
}


def parse_question(client, question: str) -> dict:
    reply = client.messages.create(
        model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
        max_tokens=512,
        tools=[RECORD_QUESTION],
        tool_choice={"type": "tool", "name": "record_question"},
        messages=[{"role": "user", "content": question}],
    )
    block = next(b for b in reply.content if b.type == "tool_use")
    return block.input
```

If the live check says the table is wrong, read the `table` description again. Claude follows it.
