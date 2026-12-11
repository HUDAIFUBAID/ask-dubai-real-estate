# ask.py - ask a question about Dubai real estate, get a real answer

import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from google import genai
from prompt import MODEL, make_prompt, clean_sql   # our own file: prompt.py

# ---------- 1. Setup ----------
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
DB_PATH = "data/dubai_sales.db"

# ---------- 2. The question ----------
question = "Which month had the most sales?"

# ---------- 3. Ask the AI for SQL ----------
response = client.models.generate_content(model=MODEL, contents=make_prompt(question))
sql = clean_sql(response.text)

print("QUESTION:", question)
print("\nSQL WRITTEN BY AI:\n", sql)

# ---------- 4. Run the SQL on the real database ----------
conn = sqlite3.connect(DB_PATH)
result = pd.read_sql(sql, conn)
conn.close()

print("\nANSWER:")
print(result)
