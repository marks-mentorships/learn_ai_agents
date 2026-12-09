"""Exercise: evaluate the analyst agent.

check_sql (the sql_guard solution), prepare (the session_guard solution), grade (the grade
solution), build_cases and run_evals (the eval_set and run_evals solutions) are ready-made
below, and so is the import of your answer() from analyst_agent.py. You write CASES and
evaluate().

TASK 1: write CASES, a list of at least 5 dicts {"id": str, "question": str, "sql": str}
about LEARN_SNOWFLAKE.RAW, as in the eval_set exercise: the question in plain words, the
sql a read-only query whose first column of its first row is the true answer. Ids are
unique. At least one case must need a JOIN of two tables, such as orders with their
payments: that is where an analyst agent goes wrong. The amount column is in cents, so
ask for dollars and divide by 100 in the sql, and put "in dollars" in the question.
Every sql runs through check_sql.

TASK 2: write evaluate(client, conn) -> dict. Run prepare(conn), build the cases with
build_cases(conn, CASES), and return run_evals(client, conn, cases, agent=...), where the
agent is a small function (client, conn, question) that returns answer(client, conn,
question) from analyst_agent.py. Return the run_evals dict as it is.

The live check runs evaluate on your real Claude client and Snowflake connection. It
expects at least 5 cases and at least 4 of them passed. Each case calls Claude 2 to 5
times. The checker prints only the count. To read the reason and the answer of each
case, run the file yourself:
    uv run python -m exercises.stage8.analyst_eval
The model may have worded a number differently, or the case may be wrong.
Lesson: lessons/stage8/capstone_brief.html
"""

import os
import re
from decimal import Decimal

from exercises.stage8.analyst_agent import answer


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
    # TODO: at least 5 dicts {"id", "question", "sql"} about LEARN_SNOWFLAKE.RAW; ids unique; at least one JOIN of two tables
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


def run_evals(client, conn, cases: list[dict], agent=answer) -> dict:
    results = []
    for case in cases:
        try:
            text = agent(client, conn, case["question"])["answer"]
        except Exception as e:
            text, verdict = "", {"passed": False, "reason": f"error: {type(e).__name__}: {e}"}
        else:
            verdict = grade(text, case["expected"])
        results.append({
            "id": case["id"], "question": case["question"], "expected": case["expected"],
            "answer": text, "passed": verdict["passed"], "reason": verdict["reason"],
        })
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    return {"passed": passed, "total": total, "pass_rate": passed / total if total else 0.0, "results": results}


def evaluate(client, conn) -> dict:
    # TODO: prepare(conn), build_cases(conn, CASES), then return run_evals(...) with an agent that calls answer()
    raise NotImplementedError("Write evaluate(): build the cases and run them through run_evals with the analyst agent.")


if __name__ == "__main__":
    import anthropic
    import snowflake.connector
    from dotenv import load_dotenv

    load_dotenv()
    client = anthropic.Anthropic()
    conn = snowflake.connector.connect(connection_name=os.environ.get("SNOWFLAKE_CONNECTION", "learn"))
    report = evaluate(client, conn)
    for r in report["results"]:
        print(f"{r['id']}: {'PASS' if r['passed'] else 'FAIL'}")
        print(f"  reason: {r['reason']}")
        print(f"  answer: {r['answer']}")
    print(f"{report['passed']} of {report['total']} passed")
