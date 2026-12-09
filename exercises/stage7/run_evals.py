"""Exercise: the eval runner.

SYSTEM, TOOLS, run_sql, describe_table, check_sql, prepare, run_tool and run_agent (the
token_budget solution), grade and build_cases (from the last two exercises) and three
ready-made CASES are below. run_default builds the cases and runs them. You write
run_evals().

TASK: write run_evals(client, conn, cases, agent=run_agent) -> dict. `cases` are dicts
that already have an "expected" value, as build_cases returns them. For every case:
- call agent(client, conn, case["question"]) with the question unchanged. Its result is
  a dict with an "answer" key.
- grade result["answer"] against case["expected"] with grade().
- if the agent raises, that case fails: its answer is "" and its reason is
  f"error: {type(e).__name__}: {e}". Then go on with the next case. One failed API call
  or one blocked query must not end the whole run, and it still counts in the total.
Return {"passed": int, "total": int, "pass_rate": float, "results": list[dict]}, where
every result is
    {"id", "question", "expected", "answer", "passed", "reason"}
in the order of the cases. pass_rate is passed / total, and 0.0 when there are no cases.

The live check runs run_default, which asks the real agent the 3 questions. It calls
Claude 2 to 4 times per case. It expects the keys passed, total and results, and at
least 2 of the 3 cases passed: a model can word an answer so that a case fails, so
one miss is not an error in your code. The checker prints only the count, so to read
the reason and the answer of each case, run the file yourself:
    uv run python -m exercises.stage7.run_evals

`client` is an anthropic.Anthropic client and `conn` a Snowflake connection. The
checker passes in fakes first, then real ones. Lesson: lessons/stage7/grading_answers.html
"""

import json
import os
import re
from decimal import Decimal

SYSTEM = (
    "You are a Snowflake analyst. Answer questions about data in Snowflake by calling the tools. "
    "Always use fully qualified table names: LEARN_SNOWFLAKE.RAW.<TABLE>, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS. "
    "Call describe_table when you do not know a table's columns, then query it with run_sql. "
    "Only read-only queries run: one SELECT, WITH, SHOW, DESCRIBE or EXPLAIN statement at a time. "
    "A tool result marked as an error says what went wrong. Read it and try another approach. "
    "Answer in one short sentence that includes the numbers you found."
)


TOOLS = [
    {
        "name": "run_sql",
        "description": (
            "Run one read-only SELECT or SHOW query on Snowflake and get back the column names and up to 50 rows. "
            "Use it to answer questions about the data, or SHOW TABLES IN SCHEMA LEARN_SNOWFLAKE.RAW to list the tables. "
            "Always use fully qualified table names, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "One Snowflake SELECT or SHOW statement with fully qualified table names."},
            },
            "required": ["sql"],
        },
    },
    {
        "name": "describe_table",
        "description": (
            "Get the column names and types of one Snowflake table. "
            "Use it before writing SQL when you do not know the columns."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "description": "A fully qualified table name, such as LEARN_SNOWFLAKE.RAW.RAW_ORDERS."},
            },
            "required": ["table"],
        },
    },
]


ALLOWED_FIRST_WORDS = {"SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"}
BLOCKED_WORDS = {
    "INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "DROP", "ALTER", "GRANT", "REVOKE",
    "TRUNCATE", "COPY", "PUT", "GET", "CALL", "EXECUTE", "USE", "UNDROP",
}
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")


def _json_value(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _strip(sql: str) -> str | None:
    out, i, n = [], 0, len(sql)
    while i < n:
        two = sql[i:i + 2]
        if two in ("--", "//"):
            end = sql.find("\n", i)
            i = n if end == -1 else end
            out.append(" ")
        elif two == "/*":
            end = sql.find("*/", i + 2)
            if end == -1:
                return None
            i = end + 2
            out.append(" ")
        elif two == "$$" and not (i and (sql[i - 1].isalnum() or sql[i - 1] in "_$")):
            end = sql.find("$$", i + 2)
            if end == -1:
                return None
            i = end + 2
            out.append(" ")
        elif sql[i] in "'\"":
            quote, i = sql[i], i + 1
            while True:
                if i >= n:
                    return None
                if quote == "'" and sql[i] == "\\":
                    i += 2
                elif sql[i] == quote and sql[i + 1:i + 2] == quote:
                    i += 2
                elif sql[i] == quote:
                    i += 1
                    break
                else:
                    i += 1
            out.append(" ")
        else:
            out.append(sql[i])
            i += 1
    return "".join(out)


def check_sql(sql: str) -> tuple[bool, str]:
    text = _strip(sql)
    if text is None:
        return False, "unterminated string, quoted name or comment: every ', \", $$ and /* must be closed"
    if not text.strip():
        return False, "empty: there is no SQL statement to run"
    if "->>" in text:
        return False, "only one statement is allowed: the pipe operator ->> runs another statement"
    parts = text.split(";")
    if not parts[-1].strip():
        parts.pop()
    if len(parts) != 1 or not parts[0].strip():
        return False, "only one statement is allowed, with at most one trailing ;"
    statement = parts[0]
    first = WORD.match(statement.lstrip())
    first_word = first.group(0).upper() if first else statement.split()[0]
    if first_word not in ALLOWED_FIRST_WORDS:
        return False, f"first word {first_word} is not allowed: start with one of {', '.join(sorted(ALLOWED_FIRST_WORDS))}"
    for word in WORD.findall(statement):
        if word.upper() in BLOCKED_WORDS:
            return False, f"blocked word {word.upper()}: this guard only lets read-only queries through"
    return True, "ok"


SETTINGS = [
    "USE ROLE LEARN_READER",
    "USE SECONDARY ROLES NONE",
    "USE WAREHOUSE LEARN_WH",
    "ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30",
    "ALTER SESSION SET QUERY_TAG = 'learn-agent'",
]


def prepare(conn) -> dict:
    cur = conn.cursor()
    try:
        for sql in SETTINGS:
            cur.execute(sql)
        cur.execute("SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()")
        role, warehouse = cur.fetchone()
        cur.execute("SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION")
        names = [d[0].lower() for d in cur.description]
        timeout = int(cur.fetchone()[names.index("value")])
    finally:
        cur.close()
    return {"role": role, "warehouse": warehouse, "timeout": timeout}


def run_sql(conn, sql: str, limit: int = 50) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = [[_json_value(v) for v in row] for row in cur.fetchmany(limit)]
    finally:
        cur.close()
    return {"columns": columns, "rows": rows}


def describe_table(conn, table: str) -> dict:
    cur = conn.cursor()
    try:
        cur.execute(f"DESCRIBE TABLE {table}")
        names = [d[0].lower() for d in cur.description]
        name_at, type_at = names.index("name"), names.index("type")
        columns = [{"name": row[name_at], "type": row[type_at]} for row in cur.fetchall()]
    finally:
        cur.close()
    return {"columns": columns}


def _text(reply) -> str:
    return "".join(block.text for block in reply.content if block.type == "text").strip()


def run_tool(conn, name: str, tool_input: dict, tool_use_id: str) -> dict:
    try:
        if name == "run_sql":
            allowed, reason = check_sql(tool_input["sql"])
            if not allowed:
                return {"type": "tool_result", "tool_use_id": tool_use_id, "content": f"Query blocked: {reason}", "is_error": True}
            content = json.dumps(run_sql(conn, tool_input["sql"]))
        elif name == "describe_table":
            content = json.dumps(describe_table(conn, tool_input["table"]))
        else:
            available = ", ".join(tool["name"] for tool in TOOLS)
            return {
                "type": "tool_result",
                "tool_use_id": tool_use_id,
                "content": f"Unknown tool {name!r}. Available tools: {available}.",
                "is_error": True,
            }
    except Exception as e:
        return {"type": "tool_result", "tool_use_id": tool_use_id, "content": f"{type(e).__name__}: {e}", "is_error": True}
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}


def run_agent(client, conn, question: str, max_turns: int = 8, max_total_tokens: int = 20000) -> dict:
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": question}]
    reply = None
    tokens = 0
    for turn in range(1, max_turns + 1):
        reply = client.messages.create(model=model, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        tokens += reply.usage.input_tokens + reply.usage.output_tokens
        if reply.stop_reason != "tool_use":
            return {"answer": _text(reply), "turns": turn, "stop": reply.stop_reason, "tokens": tokens}
        if tokens > max_total_tokens:
            return {"answer": _text(reply), "turns": turn, "stop": "budget", "tokens": tokens}
        results = [run_tool(conn, block.name, block.input, block.id) for block in reply.content if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return {"answer": _text(reply) if reply else "", "turns": max_turns, "stop": "max_turns", "tokens": tokens}


NUMBER = re.compile(r"(?<!\w)-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")


def grade(answer: str, expected) -> dict:
    if expected is None:
        return {"passed": False, "reason": "no expected value to compare with"}
    if not answer or not answer.strip():
        return {"passed": False, "reason": "the answer is empty"}
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        found = NUMBER.findall(answer)
        for text in found:
            if abs(float(text.replace(",", "")) - expected) <= max(0.01, 0.01 * abs(expected)):
                return {"passed": True, "reason": f"found {text}, expected {expected}"}
        seen = ", ".join(found) if found else "none"
        return {"passed": False, "reason": f"no number within 1% of {expected} in the answer (numbers found: {seen})"}
    if str(expected).lower() in answer.lower():
        return {"passed": True, "reason": f"the answer contains {expected!r}"}
    return {"passed": False, "reason": f"the answer does not contain {expected!r}"}


CASES: list[dict] = [
    {"id": "order_count", "question": "How many orders are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS"},
    {"id": "completed_orders", "question": "How many orders in LEARN_SNOWFLAKE.RAW.RAW_ORDERS have the status completed?",
     "sql": "SELECT COUNT(*) FROM LEARN_SNOWFLAKE.RAW.RAW_ORDERS WHERE STATUS = 'completed'"},
    {"id": "credit_card_total", "question": "What is the total of the credit_card payments in LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS, in dollars? The amount column is in cents.",
     "sql": "SELECT SUM(AMOUNT)::FLOAT / 100 FROM LEARN_SNOWFLAKE.RAW.RAW_PAYMENTS WHERE PAYMENT_METHOD = 'credit_card'"},
]


def build_cases(conn, cases=CASES) -> list[dict]:
    built = []
    cur = conn.cursor()
    try:
        for case in cases:
            allowed, reason = check_sql(case["sql"])
            if not allowed:
                raise ValueError(f"case {case['id']!r} is blocked: {reason}")
            cur.execute(case["sql"])
            row = cur.fetchone()
            value = row[0] if row else None
            if isinstance(value, Decimal):
                value = int(value) if value == int(value) else float(value)
            built.append({**case, "expected": _json_value(value)})
    finally:
        cur.close()
    return built


def run_evals(client, conn, cases: list[dict], agent=run_agent) -> dict:
    # TODO: for each case call agent(client, conn, case["question"]) and grade its answer; an agent exception is a failed case, not a crash
    raise NotImplementedError("Write run_evals(): run the agent on every case, grade it, and return the totals and results.")


def run_default(client, conn) -> dict:
    prepare(conn)
    return run_evals(client, conn, build_cases(conn, CASES))


if __name__ == "__main__":
    import anthropic
    import snowflake.connector
    from dotenv import load_dotenv

    load_dotenv()
    client = anthropic.Anthropic()
    conn = snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn"))
    report = run_default(client, conn)
    for r in report["results"]:
        print(f"{r['id']}: {'PASS' if r['passed'] else 'FAIL'}")
        print(f"  reason: {r['reason']}")
        print(f"  answer: {r['answer']}")
    print(f"{report['passed']} of {report['total']} passed")
