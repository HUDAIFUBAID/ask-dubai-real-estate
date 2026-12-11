# build_db.py - builds the app's SQLite database from the clean CSV
# Run it again any time the CSV changes.

import sqlite3
import pandas as pd

CSV_PATH = "data/dubai_sales_clean.csv"
DB_PATH = "data/dubai_sales.db"

# 1. Read the clean CSV into a pandas table (a "DataFrame")
df = pd.read_csv(CSV_PATH)
print("Rows read from CSV:", len(df))

# 2. Create (or open) the database file
conn = sqlite3.connect(DB_PATH)

# 3. Write the table into the database as "sales"
#    if_exists="replace" means: if an old "sales" table exists, replace it
df.to_sql("sales", conn, if_exists="replace", index=False)

# 4. Check: count the rows now in the database
rows_in_db = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
print("Rows in database:", rows_in_db)

conn.close()
print("Database built:", DB_PATH)