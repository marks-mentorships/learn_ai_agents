"""ai-agents-learn: build AI agents for data with the Anthropic SDK. The CLI itself comes from learn_engine."""

import contextlib
import os
from pathlib import Path

import typer
from learn_engine import run

from verifier.agent import DEFAULT_SNOWFLAKE_CONNECTION, AgentVerifier

ROOT = Path(__file__).resolve().parent.parent

app = run(
    ROOT,
    name="ai-agents-learn",
    verifiers={"agent": AgentVerifier},
    skip_note="Stages 5, 7 and 8 build on Stage 4. If you skip part of Stage 4, they may not work.",
)


def connect(name: str):
    """Open a connection using the named entry in ~/.snowflake/connections.toml."""
    import snowflake.connector

    return snowflake.connector.connect(connection_name=name)


@app.command()
def setup() -> None:
    """Create the Snowflake objects and data the course needs (runs setup/snowflake.sql; safe to rerun)."""
    # shortcut: splits on ";" after dropping "--" lines, fine for setup/snowflake.sql; use a real SQL splitter if it gains strings with ";".
    lines = (ROOT / "setup" / "snowflake.sql").read_text().splitlines()
    statements = [s.strip() for s in "\n".join(ln for ln in lines if not ln.strip().startswith("--")).split(";") if s.strip()]
    name = os.environ.get("SNOWFLAKE_CONNECTION", DEFAULT_SNOWFLAKE_CONNECTION)
    try:
        conn = connect(name)
    except Exception as e:
        typer.echo(f"Could not connect to Snowflake using connection '{name}' from ~/.snowflake/connections.toml: {e}")
        raise typer.Exit(1)
    try:
        for stmt in statements:
            try:
                with contextlib.chdir(ROOT):  # PUT paths in the script are relative to the course root
                    conn.execute_string(stmt)
            except Exception as e:
                typer.echo(f"Setup failed at this statement:\n{stmt}\n\nError: {e}")
                raise typer.Exit(1)
    finally:
        conn.close()
    typer.secho("Snowflake is set up.", fg="green", nl=False)
    typer.echo(" LEARN_WH, LEARN_READER and the RAW tables are ready.")


if __name__ == "__main__":
    app()
