# eval/run_eval.py - score the AI on the 30 test questions
#
# Run from the project folder:
#   python eval/run_eval.py               -> runs all 30 questions
#   python eval/run_eval.py --only-errors -> re-runs only the questions that
#                                            had an ERROR last time (saves quota)
#   python eval/run_eval.py --holdout     -> runs the 8 hold-out questions the
#                                            prompt rules were NOT written from
#   (the two can be combined: --holdout --only-errors)

import os
import sys
import time
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prompt import MODEL, make_prompt, clean_sql   # the same prompt the app uses
from guardrails import run_query                    # the same safety check the app uses

load_dotenv()
# timeout: if Google has not answered after 90 seconds, give up on that try
# (otherwise one stuck request can freeze the whole test)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"),
                      http_options=types.HttpOptions(timeout=90_000))
DB_PATH = "data/dubai_sales.db"
if "--holdout" in sys.argv:
    QUESTIONS_PATH = "eval/holdout_questions.csv"
    RESULTS_PATH = "eval/holdout_results.csv"
else:
    QUESTIONS_PATH = "eval/test_questions.csv"
    RESULTS_PATH = "eval/results.csv"
PAUSE_SECONDS = 13         # between questions: free tier allows only 5 requests a minute
RETRY_WAITS = [20, 40, 60] # seconds to wait before each retry when Google is busy


class DailyLimitReached(Exception):
    """Raised when the free daily quota is used up - waiting won't help today."""


def ask_ai(question):
    """Send one question to Gemini. If Google is busy (503) or we are going
    too fast (429 per minute), wait and try again. Returns the SQL text."""
    for attempt, wait in enumerate([0] + RETRY_WAITS):
        if wait:
            print(f"    Google busy or limit hit - waiting {wait}s (retry {attempt}/{len(RETRY_WAITS)})")
            time.sleep(wait)
        try:
            response = client.models.generate_content(model=MODEL, contents=make_prompt(question))
            return clean_sql(response.text)
        except Exception as error:
            code = getattr(error, "code", None)
            timed_out = "timeout" in type(error).__name__.lower() or "timed out" in str(error).lower()
            if code == 404:
                print(f"\nSTOP: Google says the model '{MODEL}' is not available to you.")
                print("Change MODEL in prompt.py to one from: python experiments/list_models.py")
                sys.exit(1)
            if code == 429 and "PerDay" in str(error):
                raise DailyLimitReached(str(error)) from error
            if (code in (429, 500, 503, 504) or timed_out) and attempt < len(RETRY_WAITS):
                continue
            raise


def values_of(df):
    """Turn a result table into a list of rows of simple, comparable values."""
    rows = []
    for row in df.itertuples(index=False):
        clean = []
        for v in row:
            if v is None or (isinstance(v, float) and pd.isna(v)):
                continue
            if isinstance(v, (int, float)):
                clean.append(float(v))
            else:
                clean.append(str(v).strip().lower())
        rows.append(clean)
    return rows


def same_value(a, b):
    """Numbers may differ by 0.5% (rounding); text must match exactly."""
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 0.005 * max(abs(a), abs(b), 1)
    return a == b


def rows_match(expected, ai, text_only=False):
    """Every expected row must find its own AI row containing all its values
    (extra AI columns are allowed, row order is ignored).
    text_only=True only checks the text values (used to spot PARTIAL answers)."""
    if len(expected) != len(ai):
        return False
    unused = list(ai)
    for exp_row in expected:
        wanted = [e for e in exp_row if not (text_only and isinstance(e, float))]
        match = None
        for ai_row in unused:
            if all(any(same_value(e, a) for a in ai_row) for e in wanted):
                match = ai_row
                break
        if match is None:
            return False
        unused.remove(match)
    return True


def grade(expected_df, ai_df):
    """PASS = right answer with its numbers.
    PARTIAL = right names (e.g. the right month) but the number is missing.
    WRONG = anything else."""
    expected, ai = values_of(expected_df), values_of(ai_df)
    if rows_match(expected, ai):
        return "PASS"
    has_text = any(isinstance(v, str) for row in expected for v in row)
    if has_text and rows_match(expected, ai, text_only=True):
        return "PARTIAL (number missing)"
    return "WRONG ANSWER"


# ---------- Which questions to run ----------
questions = pd.read_csv(QUESTIONS_PATH)
old = {}
if "--only-errors" in sys.argv and os.path.exists(RESULTS_PATH):
    previous = pd.read_csv(RESULTS_PATH)
    if "model" not in previous.columns:
        previous["model"] = "unknown"
    if (previous["model"] != MODEL).any():
        print(f"Note: some old results used another model; new answers use {MODEL}.")
    old = {r["id"]: r for r in previous.to_dict("records")
           if not str(r["status"]).startswith(("ERROR", "NOT RUN"))}
    print(f"Keeping {len(old)} earlier results, re-running {len(questions) - len(old)} questions.\n")

print(f"Model: {MODEL}\n")
conn = sqlite3.connect(DB_PATH)
results = []
daily_limit_hit = False


def save_progress():
    """Save what we have so far; questions not reached yet are marked NOT RUN.
    Called after every question, so stopping the test never loses answers."""
    done = {r["id"] for r in results}
    rest = [old[q.id] if q.id in old else   # earlier answers are kept
            {"id": q.id, "difficulty": q.difficulty, "category": q.category,
             "question": q.question, "status": "NOT RUN (stopped)", "ai_sql": "",
             "expected_sql": q.expected_sql, "model": MODEL}
            for q in questions.itertuples() if q.id not in done]
    pd.DataFrame(results + rest).sort_values("id").to_csv(RESULTS_PATH, index=False)


try:
    for q in questions.itertuples():
        if q.id in old:
            results.append(old[q.id])
            continue
        if daily_limit_hit:
            results.append({"id": q.id, "difficulty": q.difficulty, "category": q.category,
                            "question": q.question, "status": "NOT RUN (daily limit)",
                            "ai_sql": "", "expected_sql": q.expected_sql, "model": MODEL})
            continue
        print(f"[{q.id}] {q.question}")
        expected_df = pd.read_sql(q.expected_sql, conn)
        ai_sql, status = "", ""
        try:
            ai_sql = ask_ai(q.question)
            ai_df = run_query(ai_sql)
            status = grade(expected_df, ai_df)
        except DailyLimitReached:
            daily_limit_hit = True
            status = "NOT RUN (daily limit)"
        except Exception as error:
            status = "ERROR: " + str(error)[:300]
        print("   ", status)
        results.append({"id": q.id, "difficulty": q.difficulty, "category": q.category,
                        "question": q.question, "status": status, "ai_sql": ai_sql,
                        "expected_sql": q.expected_sql, "model": MODEL})
        save_progress()
        time.sleep(PAUSE_SECONDS)
except KeyboardInterrupt:
    save_progress()
    print("\nStopped with Ctrl+C. Answers so far are saved; finish later with --only-errors.")
    sys.exit(0)

conn.close()
results = pd.DataFrame(results)
results.to_csv(RESULTS_PATH, index=False)

# ---------- Score ----------
results["passed"] = results["status"] == "PASS"
answered = ~results["status"].str.startswith(("ERROR", "NOT RUN"))
print("\n========== SCORE ==========")
print(f"Model: {MODEL}")
print(f"Overall: {results['passed'].sum()} / {len(results)}  ({100 * results['passed'].mean():.0f}%)")
print(f"Of the {answered.sum()} questions actually answered: {results['passed'].sum()} correct")
print("Partial:", results["status"].str.startswith("PARTIAL").sum(),
      "  Wrong:", (results["status"] == "WRONG ANSWER").sum(),
      "  Errors:", results["status"].str.startswith("ERROR").sum(),
      "  Not run:", results["status"].str.startswith("NOT RUN").sum())
print(results.groupby("difficulty")["passed"].agg(["sum", "count"]).rename(columns={"sum": "passed", "count": "total"}))
if daily_limit_hit:
    print("\nThe free DAILY limit for this model is used up. Run again tomorrow with:")
    print("    python eval/run_eval.py --only-errors")
print(f"\nDetails saved to {RESULTS_PATH}")
