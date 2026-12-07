"""Fake Snowflake connection for engine tests. Never talks to a real account."""

from __future__ import annotations

import os


class FakeCursor:
    def __init__(self, columns: list[str], rows: list[tuple]):
        self.description = [(c,) for c in columns] if columns else None
        self._rows = list(rows)

    def fetchall(self) -> list[tuple]:
        return list(self._rows)


class FakeConnection:
    """Answers each statement from `responses`, matched by substring.

    The first key that is a substring of a statement wins; unmatched statements
    return no columns and no rows. Keys in `errors` raise instead. Every
    executed statement is recorded in `executed`, and the cwd of each
    `execute_string` call in `cwds`.
    """

    def __init__(
        self,
        responses: dict[str, tuple[list[str], list[tuple]]] | None = None,
        errors: dict[str, Exception] | None = None,
    ):
        self.responses = responses or {}
        self.errors = errors or {}
        self.executed: list[str] = []
        self.cwds: list[str] = []
        self.closed = False

    def execute_string(self, sql_text: str, remove_comments: bool = False) -> list[FakeCursor]:
        self.cwds.append(os.getcwd())
        lines = sql_text.splitlines()
        if remove_comments:
            lines = [ln for ln in lines if not ln.strip().startswith("--")]
        statements = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]
        cursors = []
        for stmt in statements:
            self.executed.append(stmt)
            for key, err in self.errors.items():
                if key in stmt:
                    raise err
            columns, rows = next(
                (resp for key, resp in self.responses.items() if key in stmt),
                ([], []),
            )
            cursors.append(FakeCursor(columns, rows))
        return cursors

    def close(self) -> None:
        self.closed = True
