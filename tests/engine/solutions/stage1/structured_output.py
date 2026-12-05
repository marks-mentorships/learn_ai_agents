import os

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
    block = next(block for block in reply.content if block.type == "tool_use")
    return block.input
