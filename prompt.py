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
- rooms (text): 'Studio', '1 B/R' ... '7 B/R', 'PENTHOUSE', plus 'Office' and 'Unknown'
- offplan_ready (text): 'Off-Plan' or 'Ready'
- freehold (text): 'Free Hold' or 'Non Free Hold'
- price_aed (number): sale price in AED
- size_sqft, size_sqm (number): size in square feet / square metres
- price_per_sqft (number): price per square foot in AED
- project (text): building or development name
- nearest_metro, nearest_mall, nearest_landmark (text, often empty)
"""


# Rules learned from the evaluation (eval/results_baseline.csv).
# Each rule fixes a mistake the AI really made in testing.
RULES = """
Rules:
1. Always return the number that answers the question next to any name
   (for "which area/month..." also return its count, average or % change).
2. The data ends on 7 December 2026, so December (month 12) has only one
   week of sales. Leave out December (month < 12) ONLY when the question asks
   you to pick or rank months (which month had the most/fewest/highest/lowest).
   For totals, counts or lists per month or quarter, include all the data.
3. "Typical" or "median" means the MEDIAN, not the average. SQLite has no
   MEDIAN function, so use this pattern (add the same WHERE in all 3 places):
     SELECT AVG(price_aed) AS median_price FROM (
       SELECT price_aed FROM sales WHERE <filter> ORDER BY price_aed
       LIMIT 2 - (SELECT COUNT(*) FROM sales WHERE <filter>) % 2
       OFFSET (SELECT (COUNT(*) - 1) / 2 FROM sales WHERE <filter>))
4. When comparing or ranking room types, leave out rooms = 'Unknown'.
"""


def make_prompt(question):
    """Build the full prompt sent to the AI for one question."""
    return f"""You are a SQL expert for Dubai real estate data.
Write ONE SQLite SELECT query that answers the question.
Use only the table and columns below. Return only the SQL, no explanation.

{SCHEMA}
{RULES}
Question: {question}
"""


def clean_sql(text):
    """Remove the ```sql ... ``` marks the AI sometimes adds."""
    return text.replace("```sql", "").replace("```", "").strip()
