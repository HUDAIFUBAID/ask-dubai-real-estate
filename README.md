# Ask Dubai Real Estate 🏙️

**An AI analytics assistant that lets anyone ask questions about Dubai property in plain English and get accurate, SQL-backed answers.**

> 🚧 Work in progress: core text-to-SQL engine working; web app, guardrails and evaluation coming next.

## The problem
Dubai's property market produces huge amounts of open transaction data, but most buyers, investors and agents can't write SQL. They wait for analysts or rely on fixed dashboards that only answer pre-planned questions.

## The solution
Type a question → an LLM (Google Gemini) writes the SQL → Python runs it on 123,294 real 2026 sales → you get the answer.

```
"Which 5 areas had the most sales?"
   → SELECT area, COUNT(*) ... GROUP BY area ORDER BY ... LIMIT 5
   → Madinat Al Mataar (12,875), Jumeirah Village Circle (8,907), ...
```

## Results so far
4 of 4 test questions answered correctly, checked against independently calculated answers:

| Question | Result |
|---|---|
| Top 5 areas by sales | ✅ exact match |
| Average villa price (column-name trap) | ✅ avoided the trap |
| Off-plan vs ready sales | ✅ exact match (74% off-plan) |
| Busiest month | ✅ January |

**Finding:** a data-dictionary note in the prompt stopped the AI from filtering villas on the wrong column, which would have returned zero rows.

## Data
123,294 home sales registered with the Dubai Land Department, 1 Jan to 7 Dec 2026 (Dubai Pulse open data), cleaned in my [Dubai Real Estate Market Analysis](https://github.com/HUDAIFUBAID) project.

## Tech stack
Python · SQLite · pandas · Google Gemini API · Streamlit (coming) · Plotly (coming)

## Run it locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python build_db.py        # builds data/dubai_sales.db from the CSV
python check_data.py      # data quality tests
python ask.py             # ask a question
```
Needs a free Gemini API key in a `.env` file: `GEMINI_API_KEY=your-key`

## Project structure
| File | Purpose |
|---|---|
| `build_db.py` | Builds the SQLite database from the clean CSV |
| `check_data.py` | Data quality tests (row count, duplicates, missing values) |
| `ask.py` | Question → AI-written SQL → answer |
| `experiments/` | First API connection tests |