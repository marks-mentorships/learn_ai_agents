"""Fixed test for exercises/stage8/analyst_agent.py. Uses a fake client and a fake
connection: no network, no Snowflake, no key."""

import importlib
import json
import os
import re
from types import SimpleNamespace

import pytest

from conftest import text_response, tool_response

module = importlib.import_module(os.environ.get("EXERCISE_MODULE", "exercises.stage8.analyst_agent"))

QUESTION = "What is the total credit card payment amount in dollars?"
SUM_SQL = "SELECT SUM(AMOUNT) AS CENTS FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS WHERE PAYMENT_METHOD = 'credit_card'"
COUNT_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DESCRIBE_SQL = "DESCRIBE TABLE LEARN_SNOWFLAKE.RAW.RAW_ORDERS"
DELETE_SQL = "DELETE FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS"
MISSING_SQL = "SELECT COUNT(*) AS N FROM LEARN_SNOWFLAKE.RAW.RAW_ORDER"


class ProgrammingError(Exception):
    """Stands in for snowflake.connector.errors.ProgrammingError."""


SCHEMA_ROWS = [
    ("RAW_CUSTOMERS", "ID", "NUMBER"),
    ("RAW_CUSTOMERS", "FIRST_NAME", "TEXT"),
    ("RAW_ORDERS", "ID", "NUMBER"),
    ("RAW_ORDERS", "ORDER_DATE", "DATE"),
    ("RAW_ORDERS", "STATUS", "TEXT"),
    ("RAW_PAYMENTS", "ORDER_ID", "NUMBER"),
    ("RAW_PAYMENTS", "AMOUNT", "NUMBER"),
]
RESULTS = {
    SUM_SQL: (["CENTS"], [(87100,)]),
    COUNT_SQL: (["N"], [(99,)]),
    DESCRIBE_SQL: (["name", "type"], [("ID", "NUMBER(38,0)"), ("STATUS", "VARCHAR(16777216)")]),
    MISSING_SQL: ProgrammingError("Object 'LEARN_SNOWFLAKE.RAW.RAW_ORDER' does not exist or not authorized."),
}
SETUP = ("USE ", "ALTER SESSION", "SELECT CURRENT_ROLE", "SHOW PARAMETERS")


def _norm(sql: str) -> str:
    return " ".join(sql.split()).upper()


def _answer_sql(sql: str):
    text = _norm(sql)
    if text.startswith(("USE ", "ALTER SESSION")):
        return (["status"], [("Statement executed successfully.",)])
    if text.startswith("SELECT CURRENT_ROLE"):
        return (["R", "W"], [("LEARN_READER", "LEARN_WH")])
    if text.startswith("SHOW PARAMETERS"):
        return (["key", "value"], [("STATEMENT_TIMEOUT_IN_SECONDS", "30")])
    if "INFORMATION_SCHEMA" in text:
        return (["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE"], SCHEMA_ROWS)
    if sql in RESULTS:
        return RESULTS[sql]
    raise AssertionError(f"the fake connection has no result for {sql!r}")


def _schema_context(conn):
    try:
        return module.schema_context(conn)
    except NotImplementedError:
        pytest.fail("schema_context() still raises NotImplementedError. Replace the raise with your code.")


def _answer(client, conn, **kwargs):
    try:
        return module.answer(client, conn, QUESTION, **kwargs)
    except NotImplementedError:
        pytest.fail("answer() still raises NotImplementedError. Write the loop.")


def _queries(conn):
    """The SQL that is neither session setup nor the schema read."""
    return [s for s in conn.executed if not _norm(s).startswith(SETUP) and "INFORMATION_SCHEMA" not in _norm(s)]


def test_schema_context_is_one_line_per_table_with_columns_and_types_in_order(fake_conn):
    text = _schema_context(fake_conn(_answer_sql))
    lines = text.split("\n")
    print(f"OUTPUT: schema_context returned\n{text}", flush=True)
    assert isinstance(text, str) and [line.split(":")[0].strip() for line in lines] == ["RAW_CUSTOMERS", "RAW_ORDERS", "RAW_PAYMENTS"], (
        "One line per table, in the order of the rows, each starting with the table name and a colon."
    )
    expected = {
        "RAW_CUSTOMERS": [("ID", "NUMBER"), ("FIRST_NAME", "TEXT")],
        "RAW_ORDERS": [("ID", "NUMBER"), ("ORDER_DATE", "DATE"), ("STATUS", "TEXT")],
        "RAW_PAYMENTS": [("ORDER_ID", "NUMBER"), ("AMOUNT", "NUMBER")],
    }
    for line in lines:
        table = line.split(":")[0].strip()
        pos = len(table)
        for column, data_type in expected[table]:
            assert column in line[pos:], f"{table}: column {column} is missing, or out of order."
            pos += line[pos:].index(column) + len(column)
            assert data_type in line[pos:], f"{table}: type {data_type} must follow column {column}."
            pos += line[pos:].index(data_type) + len(data_type)


def test_schema_context_reads_the_raw_schema_in_table_then_position_order(fake_conn):
    conn = fake_conn(_answer_sql)
    _schema_context(conn)
    sql = _norm(conn.executed[0]) if conn.executed else ""
    print(f"OUTPUT: schema_context ran {conn.executed!r}", flush=True)
    assert len(conn.executed) == 1 and "LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS" in sql, "Read LEARN_SNOWFLAKE.INFORMATION_SCHEMA.COLUMNS, with one query."
    assert re.search(r"TABLE_SCHEMA\s*=\s*'RAW'", sql), "Only the RAW schema: WHERE TABLE_SCHEMA = 'RAW'."
    assert re.search(r"SELECT\s+TABLE_NAME\s*,\s*COLUMN_NAME\s*,\s*DATA_TYPE", sql), "Select TABLE_NAME, COLUMN_NAME, DATA_TYPE, in that order."
    order = sql.split("ORDER BY")[-1] if "ORDER BY" in sql else ""
    assert "TABLE_NAME" in order and "ORDINAL_POSITION" in order and order.index("TABLE_NAME") < order.index("ORDINAL_POSITION"), (
        "ORDER BY TABLE_NAME, ORDINAL_POSITION, so every table's columns come in the order of the table."
    )


def test_answer_returns_the_documented_shape(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": SUM_SQL}, input_tokens=100, output_tokens=20),
        text_response("Credit card payments total $871.00.", input_tokens=100, output_tokens=20),
    ])
    conn = fake_conn(_answer_sql)
    result = _answer(client, conn)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result == {"answer": "Credit card payments total $871.00.", "sql": [SUM_SQL], "turns": 2, "stop": "end_turn", "tokens": 240}
    assert _queries(conn) == [SUM_SQL]


def test_prepare_runs_once_and_before_the_schema_is_read(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_1"),
        tool_response("run_sql", {"sql": SUM_SQL}, tool_id="toolu_2"),
        text_response("$871.00"),
    ])
    conn = fake_conn(_answer_sql)
    _answer(client, conn)
    executed = [_norm(s) for s in conn.executed]
    roles = [i for i, s in enumerate(executed) if s.startswith("USE ROLE LEARN_READER")]
    schema_reads = [i for i, s in enumerate(executed) if "INFORMATION_SCHEMA" in s]
    print(f"OUTPUT: USE ROLE at {roles}, schema read at {schema_reads}", flush=True)
    assert len(roles) == 1, "Call prepare(conn) once per answer, not once per turn."
    assert len(schema_reads) == 1, "Read the schema once, before the loop, not on every turn."
    assert roles[0] < schema_reads[0], "prepare first: the schema is read as LEARN_READER."
    assert "USE SECONDARY ROLES NONE" in executed


def test_the_system_prompt_has_the_schema_and_says_amounts_are_in_cents(fake_client, fake_conn):
    client = fake_client([tool_response("run_sql", {"sql": SUM_SQL}), text_response("$871.00")])
    result = _answer(client, fake_conn(_answer_sql))
    systems = [call.get("system") for call in client.calls]
    schema = _schema_context(fake_conn(_answer_sql))
    print(f"OUTPUT: system prompt of call 1:\n{systems[0]}", flush=True)
    assert result["stop"] == "end_turn"
    assert all(isinstance(s, str) for s in systems) and systems[0] == systems[1], "Pass the same system string on every call."
    assert schema in systems[0], "Put the text from schema_context(conn) in the system prompt."
    assert module.SYSTEM in systems[0], "Keep the SYSTEM rules in the prompt."
    assert "cents" in systems[0].lower(), "Say in the system prompt that amounts are in cents."


def test_a_blocked_statement_is_an_error_result_and_stays_in_the_sql_list(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": DELETE_SQL}, tool_id="toolu_del"),
        tool_response("run_sql", {"sql": SUM_SQL}, tool_id="toolu_sum"),
        text_response("I cannot delete. The total is $871.00."),
    ])
    conn = fake_conn(_answer_sql)
    result = _answer(client, conn)
    sent = client.calls[1]["messages"][-1]
    print(f"OUTPUT: sql {result['sql']!r}, ran {_queries(conn)!r}, result sent back {sent!r}", flush=True)
    assert result["sql"] == [DELETE_SQL, SUM_SQL], "sql lists every statement the agent ran, in order, the blocked one too."
    assert _queries(conn) == [SUM_SQL], "The DELETE never reaches Snowflake."
    assert sent["role"] == "user" and sent["content"][0]["tool_use_id"] == "toolu_del" and sent["content"][0].get("is_error") is True, (
        "A blocked query is a tool_result with is_error True, so Claude reads why and tries a SELECT."
    )
    assert result["stop"] == "end_turn" and result["turns"] == 3


def test_describe_table_works_and_is_not_listed_in_sql(fake_client, fake_conn):
    client = fake_client([
        tool_response("describe_table", {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}, tool_id="toolu_d"),
        text_response("RAW_ORDERS has an ID and a STATUS."),
    ])
    conn = fake_conn(_answer_sql)
    result = _answer(client, conn)
    sent = client.calls[1]["messages"][-1]["content"][0]
    print(f"OUTPUT: sql {result['sql']!r}, tool_result {sent!r}", flush=True)
    assert _queries(conn) == [DESCRIBE_SQL]
    assert json.loads(sent["content"])["columns"][0] == {"name": "ID", "type": "NUMBER(38,0)"} and not sent.get("is_error")
    assert result["sql"] == [], "sql lists the run_sql statements only."


def test_every_result_of_a_turn_goes_in_one_message_and_sql_keeps_the_order(fake_client, fake_conn):
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="tool_use", id="toolu_count", name="run_sql", input={"sql": COUNT_SQL}),
            SimpleNamespace(type="tool_use", id="toolu_describe", name="describe_table", input={"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}),
            SimpleNamespace(type="tool_use", id="toolu_sum", name="run_sql", input={"sql": SUM_SQL}),
        ],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )
    client = fake_client([both, text_response("$871.00")])
    result = _answer(client, fake_conn(_answer_sql))
    messages = client.calls[1]["messages"]
    print(f"OUTPUT: roles {[m['role'] for m in messages]!r}, sql {result['sql']!r}", flush=True)
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert [r["tool_use_id"] for r in messages[2]["content"]] == ["toolu_count", "toolu_describe", "toolu_sum"]
    assert messages[1]["content"] == both.content, "Append reply.content unchanged as the assistant message."
    assert result["sql"] == [COUNT_SQL, SUM_SQL]


def test_a_failing_query_and_an_unknown_tool_are_error_results(fake_client, fake_conn):
    both = SimpleNamespace(
        content=[
            SimpleNamespace(type="tool_use", id="toolu_bad", name="run_sql", input={"sql": MISSING_SQL}),
            SimpleNamespace(type="tool_use", id="toolu_x", name="drop_table", input={}),
        ],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )
    client = fake_client([both, text_response("That table does not exist.")])
    result = _answer(client, fake_conn(_answer_sql))
    failed, unknown = client.calls[1]["messages"][-1]["content"]
    print(f"OUTPUT: failing query {failed!r}, unknown tool {unknown!r}", flush=True)
    assert result["stop"] == "end_turn" and result["sql"] == [MISSING_SQL], "A tool that raises must not end the run."
    assert failed["tool_use_id"] == "toolu_bad" and failed.get("is_error") is True and failed["content"].startswith("ProgrammingError: "), (
        'A tool that raises is still a result: content f"{type(e).__name__}: {e}", is_error True.'
    )
    assert unknown["tool_use_id"] == "toolu_x" and unknown.get("is_error") is True and "drop_table" in unknown["content"], (
        "An unknown tool is an error tool_result that names the tool."
    )


def test_max_turns_stops_the_loop(fake_client, fake_conn):
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}, tool_id=f"toolu_{n}") for n in range(2)])
    conn = fake_conn(_answer_sql)
    result = _answer(client, conn, max_turns=2)
    print(f"OUTPUT: result {result!r}", flush=True)
    assert result["stop"] == "max_turns" and result["turns"] == 2 and result["tokens"] == 240
    assert result["sql"] == [COUNT_SQL, COUNT_SQL] and len(client.calls) == 2


def test_the_budget_stops_before_the_tools_run(fake_client, fake_conn):
    client = fake_client([
        tool_response("run_sql", {"sql": COUNT_SQL}, tool_id="toolu_1", input_tokens=5000, output_tokens=100),
        tool_response("run_sql", {"sql": SUM_SQL}, tool_id="toolu_2", input_tokens=5200, output_tokens=100),
        text_response("never sent"),
    ])
    conn = fake_conn(_answer_sql)
    result = _answer(client, conn, max_total_tokens=10000)
    print(f"OUTPUT: result {result!r}, ran {_queries(conn)!r}", flush=True)
    assert result["stop"] == "budget" and result["turns"] == 2 and result["tokens"] == 10400, "The budget is for the whole run: 5,100 + 5,300 is over 10,000."
    assert _queries(conn) == [COUNT_SQL], "The second reply's query must not run."
    assert result["sql"] == [COUNT_SQL], "A statement that did not run because of the budget is not in sql."


def test_the_budget_is_over_only_above_the_limit_and_a_final_answer_ends_normally(fake_client, fake_conn):
    exact = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 orders.")])
    over = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 orders.", input_tokens=500, output_tokens=50)])
    at_limit = _answer(exact, fake_conn(_answer_sql), max_total_tokens=240)
    after_answer = _answer(over, fake_conn(_answer_sql), max_total_tokens=300)
    print(f"OUTPUT: at the limit {at_limit!r}, over after the answer {after_answer!r}", flush=True)
    assert at_limit["stop"] == "end_turn" and at_limit["tokens"] == 240, "Stop only when the total is over the budget (>), not equal."
    assert after_answer["stop"] == "end_turn" and after_answer["tokens"] == 670 and "99" in after_answer["answer"], (
        "Check stop_reason before the budget: once Claude has answered there is nothing left to save."
    )


def test_the_request_settings(fake_client, fake_conn, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "model-from-env")
    client = fake_client([tool_response("run_sql", {"sql": COUNT_SQL}), text_response("99 orders.")])
    _answer(client, fake_conn(_answer_sql))
    for n, call in enumerate(client.calls, start=1):
        print(f"OUTPUT: call {n}: model={call.get('model')!r} max_tokens={call.get('max_tokens')!r}", flush=True)
        assert call["model"] == "model-from-env", 'Read model=os.environ.get("AGENT_MODEL", "claude-haiku-5-5") inside answer().'
        assert call["max_tokens"] == 1024 and call["tools"] == module.TOOLS
    assert [t["name"] for t in module.TOOLS] == ["run_sql", "describe_table"]
    assert client.calls[0]["messages"][0] == {"role": "user", "content": QUESTION}, "The question goes in unchanged."
