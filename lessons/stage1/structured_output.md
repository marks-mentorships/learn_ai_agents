# Structured output with a forced tool

Code cannot read a friendly paragraph. An agent often needs a reply as data: a dict with known keys that the next step can use. Asking for "JSON please" in the prompt works most of the time. Most of the time is not good enough for a program.

The reliable way is a **forced tool**. You describe a tool with a JSON schema, then tell Claude it must call that tool. Claude's reply is then a `tool_use` block whose `input` matches your schema. You never run the tool. You only want its input.

## Describe the tool

A tool has a name, a description and an `input_schema`. The schema is JSON Schema:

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
```

The descriptions matter. Claude reads them to decide what goes in each field. "Upper case, such as RAW_ORDERS" gets you `RAW_ORDERS` instead of `raw_orders`.

`required` lists the keys that must always be there.

## Force the call

Pass the tool in `tools`, and name it in `tool_choice`:

```python
reply = client.messages.create(
    model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
    max_tokens=512,
    tools=[RECORD_QUESTION],
    tool_choice={"type": "tool", "name": "record_question"},
    messages=[{"role": "user", "content": "How many completed orders are in raw_orders?"}],
)
```

Without `tool_choice`, Claude decides for itself whether to call a tool. It might answer in text instead. With `{"type": "tool", "name": ...}` it must call that tool.

## Read the result

The reply holds a `tool_use` block. Its `input` is already a Python dict:

```python
block = next(b for b in reply.content if b.type == "tool_use")
block.input
# {"metric": "count of orders", "table": "RAW_ORDERS", "filters": ["status = 'completed'"]}
```

![With tool_choice forcing record_question, the reply is a tool_use block whose input holds metric, table RAW_ORDERS and filters.](../../images/stage1/forced_tool/forced_tool_output.png)

Find the block by its type instead of assuming it is first. That keeps working if the reply ever holds a text block too.

## Common pitfalls

- **Forgetting `tool_choice`.** The call still works, but some replies come back as text and your code breaks on them.
- **A name mismatch.** The name in `tool_choice` must match the tool's `name` exactly.
- **Parsing text as JSON.** You do not need `json.loads`. `block.input` is a dict.
- **Trusting the values blindly.** The schema fixes the shape, not the meaning. Check that the table exists before you query it. Stage 4 adds guardrails for that.

## Walkthrough

1. Open `exercises/stage1/structured_output.py`.
2. Fill in the three properties and `required` in `RECORD_QUESTION`.
3. Write `parse_question`: send the tool, force it, return the tool block's `input`. Press `v`.
