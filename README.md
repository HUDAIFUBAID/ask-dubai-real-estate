# Ask Dubai Real Estate 🏙️

**An AI analytics assistant that lets anyone ask questions about Dubai property in plain English and get accurate, SQL-backed answers.**

**🚀 Live app: [ask-dubai-real-estate.streamlit.app](https://ask-dubai-real-estate.streamlit.app)**

## The problem
Dubai's property market produces huge amounts of open transaction data, but most buyers, investors and agents can't write SQL. They wait for analysts or rely on fixed dashboards that only answer pre-planned questions.

## The solution
Type a question → an LLM (Google Gemini) writes the SQL → a safety check approves it → Python runs it on 123,294 real 2026 sales → you get the answer, a chart and the SQL.

```
"Which 5 areas had the most sales?"
   → SELECT area, COUNT(*) ... GROUP BY area ORDER BY ... LIMIT 5
   → Madinat Al Mataar (12,875), Jumeirah Village Circle (8,907), ...
```

## How accurate is it?
I wrote **30 test questions** (10 easy, 10 medium, 10 hard, including trick questions) with answers calculated independently without AI, and an automatic grader (`eval/run_eval.py`).

| Difficulty | Before business rules | After business rules |
|---|---|---|
| Easy | 10 / 10 | 10 / 10 |
| Medium | 9 / 10 | 10 / 10 |
| Hard | 6 / 10 | 10 / 10 |
| **Total** | **25 / 30 (83%)** | **30 / 30 (100%)** |

**Hold-out test:** 8 new questions the rules were *not* written from (`eval/holdout_questions.csv`): **8 / 8 correct**, so the rules work beyond the original test set.

**What the AI got wrong at first, and why:** its SQL was always valid; every miss came from missing business knowledge.
- Said **December** had the fewest sales: the data ends on 7 December, so the month is incomplete.
- Gave the **average** villa price when asked for the **typical** price (median).
- Left out the **number** when naming the top area.
- Ranked **"Unknown"** as if it were a room type.

**The fix:** 4 general business rules in the prompt (`prompt.py`), not answers to specific questions.

**What testing also caught:**
- **A regression:** the first version of the December rule was too broad and broke a question that used to pass (quarterly totals). I narrowed the rule and re-tested.
- **3 mistakes in my own answer key** (a wrong extra column, a sign, and an ambiguous "biggest rise"). In each case the AI was right; I fixed the key and re-graded the saved answer.

**Finding:** a data-dictionary note stopped the AI from filtering villas on the wrong column, which would have returned zero rows.

## Safety
AI-written SQL is never trusted blindly (`guardrails.py`, tested in `test_guardrails.py`):
1. Only a single `SELECT` query is allowed: `DROP`, `DELETE`, `UPDATE`, stacked queries and similar are refused.
2. The database is opened **read-only**, so nothing can be changed even if a query slipped through.
3. Queries are stopped after 10 seconds and results capped at 1,000 rows.

## Data
123,294 home sales registered with the Dubai Land Department, 1 Jan to 7 Dec 2026 (Dubai Pulse open data), cleaned in my Dubai Real Estate Market Analysis project.

## Tech stack
Python · SQLite · pandas · Google Gemini API · Streamlit · Plotly

## Run it locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python build_db.py          # builds data/dubai_sales.db from the CSV
python check_data.py        # data quality tests
python test_guardrails.py   # safety tests
streamlit run app.py        # the web app
```
Needs a free Gemini API key in a `.env` file: `GEMINI_API_KEY=your-key`

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit web app |
| `prompt.py` | Data dictionary, business rules and the AI prompt |
| `ai.py` | Calls Gemini; handles quota and busy errors |
| `guardrails.py` | Safety check + read-only query runner |
| `presenter.py` | Answer sentence, number formatting, chart choice |
| `examples.py` | Example questions with checked SQL (work without AI quota) |
| `build_db.py` | Builds the SQLite database from the clean CSV |
| `check_data.py` | Data quality tests |
| `eval/` | 30 test questions, 8 hold-out questions, grader and results |
| `experiments/` | First API connection tests |
