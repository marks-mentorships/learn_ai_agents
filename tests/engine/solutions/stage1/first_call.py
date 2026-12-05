import os


def ask(client, question: str) -> str:
    reply = client.messages.create(
        model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5"),
        max_tokens=512,
        messages=[{"role": "user", "content": question}],
    )
    return next(block.text for block in reply.content if block.type == "text")
