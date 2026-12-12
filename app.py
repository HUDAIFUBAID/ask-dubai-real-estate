# app.py - the web app. Start it with:  streamlit run app.py

import os
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

from ai import ask_for_sql, AILimitReached, AIBusy
from build_db import build, DB_PATH
from examples import EXAMPLES
from guardrails import run_query
from presenter import summarize, pick_chart, format_value, nice_name

st.set_page_config(page_title="Ask Dubai Real Estate", page_icon="🏙️", layout="wide")
TEAL = "#0F766E"


# ---------- Make sure the database exists ----------
# On Streamlit Cloud only the CSV is uploaded (the .db file is in .gitignore),
# so the first visitor's start-up builds it. Takes about 10-20 seconds, once.
@st.cache_resource(show_spinner="Preparing the database (first start only)...")
def ensure_database():
    if not os.path.exists(DB_PATH):
        build()
    return True


ensure_database()


# ---------- Cached helpers (run once, then remembered) ----------
@st.cache_data
def data_facts():
    """Headline numbers for the side panel, straight from the database."""
    row = run_query("""SELECT COUNT(*) AS sales, COUNT(DISTINCT area) AS areas,
        SUM(price_aed) AS total_aed,
        100.0 * SUM(offplan_ready = 'Off-Plan') / COUNT(*) AS offplan_pct FROM sales""").iloc[0]
    return row


@st.cache_data
def test_score():
    """Accuracy from the latest COMPLETE evaluation run (no ERROR / NOT RUN)."""
    for path in ["eval/results.csv", "eval/results_baseline.csv"]:
        if os.path.exists(path):
            results = pd.read_csv(path)
            unfinished = results["status"].str.startswith(("ERROR", "NOT RUN")).any()
            if not unfinished:
                return int((results["status"] == "PASS").sum()), len(results)
    return None


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def ai_sql(question):
    """Ask the AI once per question; the same question again uses the saved SQL
    (saves the free quota)."""
    return ask_for_sql(question)


def get_answer(question):
    """Return (sql, result_table, source) for a question."""
    example = next((e for e in EXAMPLES if e["question"] == question), None)
    if example:
        return example["sql"], run_query(example["sql"]), "Saved example (checked answer)"
    sql = ai_sql(question)
    try:
        return sql, run_query(sql), "Written by Gemini AI"
    except sqlite3.Error as error:
        # Self-correction: show the AI its error once and let it fix the query
        fixed_sql = ask_for_sql(question, failed_sql=sql, error=str(error))
        return fixed_sql, run_query(fixed_sql), "Written by Gemini AI (corrected once)"


def table_for_display(df):
    """Format numbers (12,875 / AED 3,340,000) and tidy column names."""
    shown = df.copy()
    for column in shown.columns:
        if pd.api.types.is_numeric_dtype(shown[column]):
            shown[column] = [format_value(v, column) for v in shown[column]]
    shown.columns = [nice_name(c) for c in shown.columns]
    return shown


def draw_chart(df):
    choice = pick_chart(df)
    if choice is None:
        return
    kind, name_col, value_col = choice
    labels = {name_col: nice_name(name_col), value_col: nice_name(value_col)}
    if kind == "line":
        fig = px.line(df, x=name_col, y=value_col, markers=True, labels=labels)
        fig.update_traces(line_color=TEAL)
        height = 360
    else:
        fig = px.bar(df, x=value_col, y=name_col, orientation="h", labels=labels)
        fig.update_traces(marker_color=TEAL)
        # keep the result's order, first row at the top
        fig.update_yaxes(categoryorder="array", categoryarray=list(df[name_col])[::-1])
        height = 90 + 42 * len(df)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10),
                      plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig)


# ---------- Page ----------
st.title("Ask Dubai Real Estate")
st.caption("AI answers from 123,294 Dubai home sales, 1 Jan to 7 Dec 2026 (Dubai Land Department)")

main, side = st.columns([2, 1], gap="large")

with side:
    facts = data_facts()
    st.subheader("About the data")
    c1, c2 = st.columns(2)
    c1.metric("Home sales", f"{int(facts['sales']):,}")
    c2.metric("Areas", f"{int(facts['areas'])}")
    c1.metric("Total value (AED)", f"{facts['total_aed'] / 1e9:,.0f}B")
    c2.metric("Off-plan", f"{facts['offplan_pct']:.0f}%")

    score = test_score()
    st.subheader("How accurate is it?")
    if score:
        passed, total = score
        st.metric("Correct on test questions", f"{100 * passed / total:.0f}%", help="Checked against answers calculated without AI")
        st.caption(f"{passed} of {total} test questions with known answers, including trick questions.")
    else:
        st.caption("Test results not available yet.")

    st.subheader("How it works")
    st.markdown("1. You ask in plain English\n"
                "2. Gemini AI writes the SQL\n"
                "3. A safety check allows only read-only queries\n"
                "4. The query runs on the real data\n"
                "5. You get the answer, a chart and the SQL")

with main:
    if "q" not in st.session_state:
        st.session_state.q = ""
        st.session_state.run = False

    def use_example(question):
        st.session_state.q = question
        st.session_state.run = True

    question = st.text_input("Ask a question about Dubai property", key="q",
                             placeholder="e.g. Which 5 areas had the most sales?")
    if st.button("Ask", type="primary"):
        st.session_state.run = True

    st.caption("Or try an example (instant, checked answers):")
    buttons = st.columns(3)
    for i, example in enumerate(EXAMPLES):
        buttons[i % 3].button(example["label"], key=f"ex{i}",
                              on_click=use_example, args=(example["question"],))

    question = st.session_state.q.strip()   # an example click may have changed it
    if st.session_state.run and question:
        st.divider()
        try:
            with st.spinner("Writing and running the SQL..."):
                sql, result, source = get_answer(question)
        except AILimitReached:
            st.warning("Today's free AI limit is used up. The example buttons above still work. Please try your own question tomorrow.")
            st.stop()
        except AIBusy:
            st.warning("Google's AI is busy right now. Please try again in a minute.")
            st.stop()
        except ValueError as error:          # refused by the safety check
            st.error(f"The AI wrote a query that is not allowed, so it was not run. {error}")
            st.stop()
        except Exception as error:
            st.error(f"Sorry, that question could not be answered. ({error})")
            st.stop()

        st.subheader("Answer")
        st.markdown(summarize(result))
        draw_chart(result)
        if not result.empty:
            st.dataframe(table_for_display(result), hide_index=True)
        with st.expander("Show SQL"):
            st.code(sql, language="sql")
            st.caption(f"Safety check passed: read-only SELECT query. Source: {source}.")

st.divider()
st.caption("Built by Hudaif Ubaid · Python · SQLite · Google Gemini · Streamlit · "
           "[Code on GitHub](https://github.com/HUDAIFUBAID/ask-dubai-real-estate)")
