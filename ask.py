# ask.py - ask a question about Dubai real estate, get a real answer

import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from google import genai

# ---------- 1. Setup ----------
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.8-flash"
DB_PATH = "data/dubai_sales.db"

# ---------- 2. Describe the REAL table to the AI ----------
# This is our "data dictionary": the column names plus notes that
# stop the AI from making common mistakes.
schema = """
Table: sales  (123,294 Dubai home sales, 1 Jan - 7 Dec 2026, all prices in AED)

Columns:
- transaction_id (text): unique ID of the sale
- date (text, 'YYYY-MM-DD HH:MM:SS'): date and time of the sale
- month (integer 1-12), month_name (text 'Jan'..'Dec'), quarter (text 'Q1'..'Q4')
- area (text): area name, e.g. 'Jumeirah Village Circle', 'Business Bay', 'Dubai Marina'
- property_sub_type (text): 'Flat' or 'Villa'   <- use THIS for flat vs villa
- property_type (text): 'Unit', 'Building', 'Land'  <- do NOT use for flat vs villa
- rooms (text): 'Studio', '1 B/R', '2 B/R', '3 B/R', '4 B/R', '5 B/R', 'PENTHOUSE'
- offplan_ready (text): 'Off-Plan' or 'Ready'
- freehold (text): 'Free Hold' or 'Non Free Hold'
- price_aed (number): sale price in AED
- size_sqft, size_sqm (number): size in square feet / square metres
- price_per_sqft (number): price per square foot in AED
- project (text): building or development name
- nearest_metro, nearest_mall, nearest_landmark (text, often empty)
"""

# ---------- 3. The question ----------
question = "Which month had the most sales?"

# ---------- 4. Ask the AI for SQL ----------
prompt = f"""You are a SQL expert for Dubai real estate data.
Write ONE SQLite SELECT query that answers the question.
Use only the table and columns below. Return only the SQL, no explanation.

{schema}

Question: {question}
"""
response = client.models.generate_content(model=MODEL, contents=prompt)
sql = response.text

# The AI sometimes wraps SQL in ```sql ... ``` marks - remove them
sql = sql.replace("```sql", "").replace("```", "").strip()

print("QUESTION:", question)
print("\nSQL WRITTEN BY AI:\n", sql)

# ---------- 5. Run the SQL on the real database ----------
conn = sqlite3.connect(DB_PATH)
result = pd.read_sql(sql, conn)
conn.close()

print("\nANSWER:")
print(result)