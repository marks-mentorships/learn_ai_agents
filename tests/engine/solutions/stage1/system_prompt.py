import os

SYSTEM = (
    "You are a Snowflake analyst. Reply with SQL only, written in Snowflake SQL. "
    "Use no markdown fences and add no explanation."
)


def strip_fences(text: str) -> str:
    """Remove surrounding whitespace and any ``` fence lines from a reply."""
    lines = [line for line in text.strip().splitlines() if not line.strip().startswith("```")]
    return "\n".join(lines).strip()


def ask_analyst(client, question: str) -> str:
    reply = client.messages.create(
        model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
        max_tokens=512,
        system=SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    text = next(block.text for block in reply.content if block.type == "text")
    return strip_fences(text)
