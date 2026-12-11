# check_data.py - quick quality checks on the app's database

import sqlite3

conn = sqlite3.connect("data/dubai_sales.db")

def check(name, sql, expected):
    """Run one SQL check and print PASS or FAIL."""
    result = conn.execute(sql).fetchone()[0]
    status = "PASS" if result == expected else "FAIL"
    print(f"{status}: {name} -> got {result}, expected {expected}")

# Test 1: all sales are there
check("Total rows", "SELECT COUNT(*) FROM sales", 123294)

# Test 2: no hidden line breaks in parking (char(10) = new line)
check("Parking line breaks",
      "SELECT COUNT(*) FROM sales WHERE instr(parking, char(10)) > 0", 0)

# Test 3: no duplicate transactions
check("Duplicate transaction IDs",
      "SELECT COUNT(*) - COUNT(DISTINCT transaction_id) FROM sales", 0)

# Test 4: every sale has a price
check("Missing prices",
      "SELECT COUNT(*) FROM sales WHERE price_aed IS NULL", 0)

conn.close()