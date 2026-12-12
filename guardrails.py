# guardrails.py - safety checks before any AI-written SQL touches the database
#
# Two layers of protection ("defence in depth"):
#   1. check_sql()  - reads the SQL and refuses anything that is not a single,
#                     read-only SELECT query.
#   2. run_query()  - opens the database in READ-ONLY mode, so even if a bad
#                     query slipped past layer 1, SQLite itself refuses to
#                     change anything. It also stops queries that run too long
#                     and caps how many rows come back.

import re
import time
import sqlite3
import pandas as pd

DB_PATH = "data/dubai_sales.db"
MAX_ROWS = 1000        # never return more rows than this
MAX_SECONDS = 10       # stop any query that runs longer than this

FORBIDDEN = ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER",
             "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX", "TRUNCATE"]


def _strip_text_and_comments(sql):
    """Remove quoted text and comments, so a word like 'Update' inside an
    area name or a comment is not mistaken for a command."""
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)      # 'quoted text'
    sql = re.sub(r'"(?:[^"]|"")*"', '""', sql)      # "quoted names"
    sql = re.sub(r"--[^\n]*", " ", sql)             # -- comments
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)  # /* comments */
    return sql


def check_sql(sql):
    """Return (True, "OK") if the SQL is safe to run, else (False, reason)."""
    if not sql or not sql.strip():
        return False, "The AI returned no SQL."

    code = _strip_text_and_comments(sql).strip().rstrip(";").strip()

    if ";" in code:
        return False, "Only one query is allowed at a time."

    first_word = code.split()[0].upper() if code.split() else ""
    if first_word not in ("SELECT", "WITH"):
        return False, f"Only SELECT queries are allowed (this one starts with {first_word})."

    for word in FORBIDDEN:
        if re.search(rf"\b{word}\b", code, flags=re.I):
            return False, f"The query contains a forbidden command: {word}."

    return True, "OK"


def run_query(sql):
    """Check the SQL, then run it read-only. Returns a pandas table.
    Raises ValueError with a friendly message if the SQL is refused."""
    ok, reason = check_sql(sql)
    if not ok:
        raise ValueError(reason)

    # mode=ro -> SQLite opens the file read-only: no change is possible
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    start = time.time()
    # SQLite calls this every 10,000 steps; returning 1 cancels the query
    conn.set_progress_handler(lambda: 1 if time.time() - start > MAX_SECONDS else 0, 10_000)
    try:
        cursor = conn.execute(sql)
        columns = [c[0] for c in cursor.description]
        rows = cursor.fetchmany(MAX_ROWS)
    except sqlite3.OperationalError as error:
        if "interrupted" in str(error):
            raise ValueError(f"The query took longer than {MAX_SECONDS} seconds and was stopped.")
        raise
    finally:
        conn.close()
    return pd.DataFrame(rows, columns=columns)
