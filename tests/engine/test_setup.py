import re
from pathlib import Path

from typer.testing import CliRunner

from cli import main as cli_main
from tests.engine.fakes import FakeConnection

ROOT = Path(__file__).resolve().parents[2]
SQL = (ROOT / "setup" / "snowflake.sql").read_text()
runner = CliRunner()


def _patch(monkeypatch, conn=None, fail=False):
    names = []

    def fake_connect(name):
        names.append(name)
        if fail:
            raise RuntimeError("no connection")
        return conn

    monkeypatch.setattr(cli_main, "connect", fake_connect)
    return names


def test_setup_runs_the_script_from_the_course_root(monkeypatch):
    conn = FakeConnection()
    monkeypatch.delenv("SNOWFLAKE_CONNECTION", raising=False)
    names = _patch(monkeypatch, conn)
    result = runner.invoke(cli_main.app, ["setup"])
    assert result.exit_code == 0, result.output
    assert names == ["learn"]
    assert conn.executed[0] == "USE ROLE ACCOUNTADMIN"
    assert any(s.startswith("PUT file://data/raw_orders.csv") for s in conn.executed)
    assert set(conn.cwds) == {str(ROOT)}
    assert conn.closed


def test_setup_uses_the_named_connection(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_CONNECTION", "learn_x")
    names = _patch(monkeypatch, FakeConnection())
    assert runner.invoke(cli_main.app, ["setup"]).exit_code == 0
    assert names == ["learn_x"]


def test_setup_reports_the_failing_statement_and_stops(monkeypatch):
    conn = FakeConnection(errors={"CREATE ROLE IF NOT EXISTS LEARN_READER": RuntimeError("Insufficient privileges")})
    _patch(monkeypatch, conn)
    result = runner.invoke(cli_main.app, ["setup"])
    assert result.exit_code == 1
    assert "CREATE ROLE IF NOT EXISTS LEARN_READER" in result.output and "Insufficient privileges" in result.output
    assert not any("COPY INTO" in s for s in conn.executed)
    assert "Traceback" not in result.output
    assert conn.closed


def test_setup_survives_connection_failure(monkeypatch):
    _patch(monkeypatch, fail=True)
    result = runner.invoke(cli_main.app, ["setup"])
    assert result.exit_code == 1
    assert "no connection" in result.output and "Traceback" not in result.output


def test_script_never_replaces_and_has_no_load_warehouse():
    assert "OR REPLACE" not in SQL.upper()
    assert "LEARN_WH_LOAD" not in SQL


def test_script_put_paths_exist():
    paths = re.findall(r"file://(\S+)", SQL)
    assert len(paths) == 3
    for rel in paths:
        assert (ROOT / rel).is_file(), rel
