# prompt.py - the data dictionary and prompt, shared by ask.py and run_eval.py
# Change the prompt HERE and both files use the new version.

import os
from dotenv import load_dotenv

load_dotenv()

# The Gemini model used everywhere. To try another one, change it here only
# (or add a line GEMINI_MODEL=model-name to your .env file).
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

SCHEMA = """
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


def make_prompt(question):
    """Build the full prompt sent to the AI for one question."""
    return f"""You are a SQL expert for Dubai real estate data.
Write ONE SQLite SELECT query that answers the question.
Use only the table and columns below. Return only the SQL, no explanation.

{SCHEMA}

Question: {question}
"""


def clean_sql(text):
    """Remove the ```sql ... ``` marks the AI sometimes adds."""
    return text.replace("```sql", "").replace("```", "").strip()
