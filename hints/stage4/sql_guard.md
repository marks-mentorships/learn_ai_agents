## Hint 1

Do it in two passes.

1. **Strip.** Walk the SQL one character at a time and copy only code to a new string. When you reach `--`, `//`, `/*`, `'`, `"` or a `$$` that starts a string, skip to the end of that piece and copy a single space instead. If the end never comes, the query is blocked as unterminated.
2. **Check.** On what is left: is it empty? Does `split(";")` give one statement, after dropping one empty piece at the end? Is the first word allowed? Is any whole word blocked?

Doing it in this order is what makes `SELECT 'drop table x'` pass: by the time you look for words, the string is gone.

## Hint 2

Whole words come from a regular expression, not from `in`:

```python
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
WORD.findall("SELECT updated_at FROM t")   # ['SELECT', 'updated_at', 'FROM', 't']
```

`"UPDATE" in "UPDATED_AT"` is `True`, but `updated_at` is not in `BLOCKED_WORDS`.

Inside a single-quoted string, two things do not end it: `''` (skip both quotes) and a backslash (skip it and the next character). Inside a double-quoted name, `""` does not end it. A `$$` only starts a string when the character before it is not a letter, digit, `_` or `$`, because `a$$b` is a legal column name.

For the statement count:

```python
parts = text.split(";")
if not parts[-1].strip():
    parts.pop()           # one trailing ; is fine
# now exactly one part, and it is not blank
```

The pipe operator `->>` also chains statements: `SHOW STAGES ->> REMOVE @s` runs the `REMOVE`. Once comments and strings are gone, any `->>` that is left means more than one statement, so block it before you split.

## Hint 3

```python
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")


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


def guarded_run_sql(conn, sql: str, limit: int = 50) -> dict:
    allowed, reason = check_sql(sql)
    if not allowed:
        return {"error": reason}
    return run_sql(conn, sql, limit)
```

The live check needs a working `[learn]` connection (or the one in `SNOWFLAKE_CONNECTION`), but sends no query: the `DELETE` is blocked before `conn` is touched.
