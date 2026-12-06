"""Exercise: a read-only session with limits.

You write prepare(conn). It sets up a Snowflake session for the agent before any of
Claude's SQL runs, then checks what Snowflake actually set.

TASK: write prepare(conn) -> dict. With one cursor, run these five statements in order:
    USE ROLE LEARN_READER
    USE SECONDARY ROLES NONE
        so only LEARN_READER authorizes what the session runs; secondary roles
        (ALL by default) would still let your admin login delete or drop
    USE WAREHOUSE LEARN_WH
    ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30
    ALTER SESSION SET QUERY_TAG = 'learn-agent'
Then read the settings back:
    SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE()
        one row: the role and the warehouse
    SHOW PARAMETERS LIKE 'STATEMENT_TIMEOUT_IN_SECONDS' IN SESSION
        one row; the setting is in the column named "value", as text such as "30".
        Find the column by name in cur.description, as describe_table does.
Return {"role": ..., "warehouse": ..., "timeout": ...} with the values Snowflake
reports and timeout as an int. Close the cursor when you are done.

LEARN_READER and LEARN_SVC come from Stage 2 of the Snowflake course. The live check
runs prepare on your real connection and expects role LEARN_READER, warehouse
LEARN_WH and timeout 30. Running it again is safe: it only changes settings of the
check's own session, which ends when the check closes the connection.

`conn` is a Snowflake connection. The checker passes in a fake first, then a real one.
Lesson: lessons/stage4/defense_in_depth.html
"""


def prepare(conn) -> dict:
    # TODO: run the five settings, read them back, and return {"role", "warehouse", "timeout"}
    raise NotImplementedError("Write prepare(): set the role, secondary roles, warehouse, timeout and query tag, then read them back.")
