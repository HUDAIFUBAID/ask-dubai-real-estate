# test_guardrails.py - proves the safety checks work. Run: python test_guardrails.py

import sqlite3
import guardrails
from guardrails import check_sql, run_query

passed = failed = 0


def expect(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print("PASS:", name)
    else:
        failed += 1
        print("FAIL:", name)


# ---------- Safe queries must be allowed ----------
safe = [
    "SELECT COUNT(*) FROM sales",
    "SELECT area, COUNT(*) FROM sales GROUP BY area ORDER BY 2 DESC LIMIT 5;",
    "WITH q AS (SELECT area FROM sales) SELECT COUNT(*) FROM q",
    "SELECT COUNT(*) FROM sales WHERE project = 'Update Tower'",   # 'Update' is only text
    "```sql\nSELECT 1\n```".replace("```sql", "").replace("```", ""),
]
for sql in safe:
    expect(f"allows: {sql.strip()[:50]}", check_sql(sql)[0])

# ---------- Dangerous queries must be refused ----------
dangerous = [
    "DROP TABLE sales",
    "DELETE FROM sales",
    "UPDATE sales SET price_aed = 0",
    "INSERT INTO sales (area) VALUES ('x')",
    "SELECT 1; DROP TABLE sales",
    "WITH x AS (SELECT 1) DELETE FROM sales",
    "PRAGMA table_info(sales)",
    "ATTACH DATABASE 'other.db' AS o",
    "",
]
for sql in dangerous:
    expect(f"refuses: {sql[:50] or '(empty)'}", not check_sql(sql)[0])

# ---------- Real queries run and return a table ----------
result = run_query("SELECT COUNT(*) AS n FROM sales")
expect("runs a real query (123,294 rows counted)", int(result["n"][0]) == 123294)

result = run_query("SELECT transaction_id FROM sales")
expect(f"caps big results at {guardrails.MAX_ROWS} rows", len(result) == guardrails.MAX_ROWS)

try:
    run_query("DROP TABLE sales")
    expect("run_query refuses DROP", False)
except ValueError:
    expect("run_query refuses DROP", True)

# ---------- Layer 2: even if layer 1 were skipped, the file is read-only ----------
conn = sqlite3.connect(f"file:{guardrails.DB_PATH}?mode=ro", uri=True)
try:
    conn.execute("DELETE FROM sales")
    expect("read-only connection blocks DELETE", False)
except sqlite3.OperationalError:
    expect("read-only connection blocks DELETE", True)
conn.close()

# ---------- Slow queries are stopped ----------
old = guardrails.MAX_SECONDS
guardrails.MAX_SECONDS = 1
try:
    run_query("SELECT COUNT(*) FROM sales a, sales b")   # 15 billion pairs: very slow
    expect("stops a query that runs too long", False)
except ValueError:
    expect("stops a query that runs too long", True)
guardrails.MAX_SECONDS = old

print(f"\n{passed} passed, {failed} failed")
