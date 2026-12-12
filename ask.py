# ask.py - ask a question about Dubai real estate, get a real answer

import os
from dotenv import load_dotenv
from google import genai
from prompt import MODEL, make_prompt, clean_sql   # our own file: prompt.py
from guardrails import run_query                    # our own file: guardrails.py

# ---------- 1. Setup ----------
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# ---------- 2. The question ----------
question = "Which month had the most sales?"

# ---------- 3. Ask the AI for SQL ----------
response = client.models.generate_content(model=MODEL, contents=make_prompt(question))
sql = clean_sql(response.text)

print("QUESTION:", question)
print("\nSQL WRITTEN BY AI:\n", sql)

# ---------- 4. Safety check, then run the SQL read-only ----------
result = run_query(sql)

print("\nANSWER:")
print(result)
