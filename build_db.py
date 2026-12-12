# build_db.py - builds the app's SQLite database from the clean CSV
# Run it yourself with:  python build_db.py
# The web app also calls build() automatically if the database is missing
# (for example on Streamlit Cloud, where only the CSV is uploaded).

import sqlite3
import pandas as pd

CSV_PATH = "data/dubai_sales_clean.csv"
DB_PATH = "data/dubai_sales.db"


def build(csv_path=CSV_PATH, db_path=DB_PATH):
    """Read the clean CSV and write it into the database as table 'sales'.
    Returns the number of rows in the database."""
    df = pd.read_csv(csv_path)
    conn = sqlite3.connect(db_path)
    # if_exists="replace": an old "sales" table is replaced
    df.to_sql("sales", conn, if_exists="replace", index=False)
    rows_in_db = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    conn.close()
    if rows_in_db != len(df):
        raise RuntimeError(f"Row count mismatch: CSV {len(df)}, database {rows_in_db}")
    return rows_in_db


# This part only runs when you start the file yourself, not when the app imports it
if __name__ == "__main__":
    print("Rows in database:", build())
    print("Database built:", DB_PATH)
