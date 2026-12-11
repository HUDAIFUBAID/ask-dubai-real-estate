# test_llm.py - first test: ask Gemini to turn a question into SQL

import os
from dotenv import load_dotenv
from google import genai

# 1. Connect to Gemini (same as before)
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# 2. Choose the model - kept in one variable so it is easy to change later
MODEL = "gemini-3.8-flash"

# 3. Describe our table to the AI (this is called the "schema")
schema = """
Table: transactions
Columns:
- transaction_date (date)
- area (text, e.g. 'Dubai Marina', 'Business Bay')
- property_type (text: 'Apartment', 'Villa', 'Land')
- price_aed (number, sale price in AED)
- size_sqm (number, size in square metres)
"""

# 4. A question in plain English
question = "What is the average price per square metre in Dubai Marina?"

# 5. Build the prompt: instructions + schema + question
prompt = f"""You are a SQL expert. Write ONE SQLite query that answers the question.
Use only the table and columns below. Return only the SQL, nothing else.

{schema}

Question: {question}
"""

# 6. Send the prompt to Gemini and print the reply
response = client.models.generate_content(model=MODEL, contents=prompt)
print(response.text)