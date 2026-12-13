# app.py - the web app. Start it with:  streamlit run app.py

import html
import os
import sqlite3
import time
import pandas as pd
import plotly.express as px
import streamlit as st

from ai import ask_for_sql, AILimitReached, AIBusy
from build_db import build, DB_PATH
from examples import EXAMPLES
from guardrails import run_query
from presenter import summarize, pick_chart, format_value, nice_name

st.set_page_config(page_title="Ask Dubai Real Estate", page_icon="🏙️", layout="wide")
TEAL, NAVY = "#0F766E", "#0F1F33"

# ---------- Look and feel (CSS) ----------
st.markdown("""
<style>
header[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 1120px; padding-top: 0; padding-bottom: 3rem;}
.stApp {background: #F4F6F8;}

/* Dark full-width top section */
.hero {background: #0B1626; color: #FFFFFF;
       margin: 0 calc(50% - 50vw); padding: 18px calc(50vw - 50%) 34px;}
.topbar {display: flex; justify-content: space-between; align-items: center; gap: 12px;
         flex-wrap: wrap; padding: 8px 0 22px; border-bottom: 1px solid #1E2D40; margin-bottom: 26px;}
.brand {display: flex; align-items: center; gap: 12px;}
.brand-name {font-weight: 700; font-size: 1.05rem; color: #FFFFFF;}
.brand-sub {font-size: 0.78rem; color: #8FA1B5;}
.topbar a {color: #FFFFFF; text-decoration: none; font-size: 0.85rem; border: 1px solid #2B3D52;
           border-radius: 8px; padding: 8px 12px;}
.hero-card {background: #0F2233; border: 1px solid #1F3B4A; border-radius: 18px; padding: 28px 30px;}
.hero-card h1 {color: #FFFFFF; font-size: 2.3rem; margin: 0 0 8px; padding: 0;}
.hero-card h1 span {color: #E9C46A;}
.hero-card p {color: #C9D4E0; margin: 0 0 20px; font-size: 1.02rem;}
.stats {display: flex; flex-wrap: wrap; gap: 12px;}
.stat {display: flex; align-items: center; gap: 10px; background: #13293B; border: 1px solid #24435A;
       border-radius: 12px; padding: 10px 14px;}
.stat b {display: block; color: #FFFFFF; font-size: 0.98rem;}
.stat small {color: #8FA1B5; font-size: 0.75rem;}
.stat.good {border-color: #1F6F63; background: #10302F;}

/* Search card */
[data-testid="stForm"] {background: #FFFFFF; border: 1px solid #E2E8EE; border-radius: 14px;
                         padding: 14px 16px; box-shadow: 0 6px 20px rgba(11,22,38,0.08); margin-top: 22px;}
[data-testid="stForm"] input {font-size: 1.02rem; min-height: 46px;}

.section-label {font-size: 0.75rem; font-weight: 600; letter-spacing: 0.07em;
                text-transform: uppercase; color: #52637A; margin: 18px 0 6px;}
div.stButton > button {border-radius: 999px; border: 1px solid #D5DEE6; background: #FFFFFF; color: #0F1F33;}
div.stButton > button:hover {border-color: #0F766E; color: #0F766E; background: #E6F4F2;}

/* Answer card */
.st-key-answer {background: #FFFFFF; border: 1px solid #CFE7E3; border-left: 4px solid #0F766E;
                border-radius: 14px; padding: 0 0 12px; margin-top: 18px; overflow: hidden;}
.answer-head {background: #E6F4F2; padding: 12px 18px; display: flex; justify-content: space-between;
              align-items: flex-start; gap: 12px; flex-wrap: wrap;}
.answer-head .tag {font-weight: 600; color: #0F5F58; font-size: 0.9rem;}
.answer-head .q {color: #33445A; font-size: 0.92rem; margin-top: 2px;}
.answer-head .meta {font-size: 0.8rem; color: #52637A;}
.pill-ok {background: #D3EFEA; color: #0F5F58; border-radius: 999px; padding: 3px 10px; font-size: 0.78rem;
          margin-right: 8px;}
.big-number {font-size: 2.2rem; font-weight: 700; color: #0F1F33; margin: 6px 0 0;}
.big-label {color: #52637A; font-size: 0.85rem; margin-bottom: 8px;}
.answer-text {font-size: 1.08rem; line-height: 1.6; margin: 8px 0;}
.insights {background: #F7FAFB; border: 1px solid #E2E8EE; border-radius: 12px; padding: 14px 16px;}
.insights h4 {margin: 0 0 8px; font-size: 0.95rem; color: #0F1F33;}
.insights li {font-size: 0.88rem; color: #33445A; margin-bottom: 4px;}
.footer {text-align: center; color: #52637A; font-size: 0.85rem; margin-top: 2.5rem;}
.footer a {color: #0F766E;}
</style>
""", unsafe_allow_html=True)

ICON = {  # small line icons (inline SVG) for the stat cards
    "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>',
}


def show_html(markup):
    """Show raw HTML. Lines are un-indented first: Streamlit's markdown would
    otherwise turn indented lines into a code block."""
    st.markdown("\n".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def icon(name, color="#E9C46A"):
    return (f'<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON[name]}</svg>')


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
    """Headline numbers, straight from the database."""
    return run_query("""SELECT COUNT(*) AS sales, COUNT(DISTINCT area) AS areas,
        SUM(price_aed) AS total_aed,
        100.0 * SUM(offplan_ready = 'Off-Plan') / COUNT(*) AS offplan_pct FROM sales""").iloc[0]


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


def make_chart(df):
    """Return a Plotly chart for the result, or None if a chart would not help."""
    choice = pick_chart(df)
    if choice is None:
        return None
    kind, name_col, value_col = choice
    labels = {name_col: nice_name(name_col), value_col: nice_name(value_col)}
    if kind == "line":
        fig = px.line(df, x=name_col, y=value_col, markers=True, labels=labels)
        fig.update_traces(line_color=TEAL, line_width=3)
        height = 380
    else:
        fig = px.bar(df, x=value_col, y=name_col, orientation="h", labels=labels, text_auto=",.0f")
        fig.update_traces(marker_color=TEAL)
        # keep the result's order, first row at the top
        fig.update_yaxes(categoryorder="array", categoryarray=list(df[name_col])[::-1])
        height = 110 + 46 * len(df)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10),
                      plot_bgcolor="white", paper_bgcolor="white", font_color=NAVY)
    return fig


# ---------- Header ----------
facts = data_facts()
score = test_score()
accuracy_stat = (f'<div class="stat good">{icon("check", "#5EEAD4")}<div><b>{100 * score[0] / score[1]:.0f}% verified accuracy</b>'
                 f'<small>{score[1]} benchmark test questions</small></div></div>') if score else ""
show_html(f"""
<div class="hero">
  <div class="topbar">
    <div class="brand">
      <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true"><rect x="4" y="14" width="6" height="14" fill="#2DD4BF"/><rect x="12" y="4" width="8" height="24" fill="#E9C46A"/><rect x="22" y="10" width="6" height="18" fill="#2DD4BF"/></svg>
      <div><div class="brand-name">Ask Dubai Real Estate</div>
      <div class="brand-sub">Powered by Dubai Land Department (DLD) data</div></div>
    </div>
    <a href="https://github.com/HUDAIFUBAID/ask-dubai-real-estate" target="_blank">View code on GitHub</a>
  </div>
  <div class="hero-card">
    <h1>Ask Dubai <span>Real Estate</span></h1>
    <p>Ask any question about Dubai home sales in plain English. AI writes safe SQL and answers from DLD transaction records.</p>
    <div class="stats">
      <div class="stat">{icon("home")}<div><b>{int(facts['sales']):,}</b><small>home sales</small></div></div>
      <div class="stat">{icon("pin")}<div><b>{int(facts['areas'])}</b><small>areas</small></div></div>
      <div class="stat">{icon("trend")}<div><b>AED {facts['total_aed'] / 1e9:,.0f}B</b><small>total sales value</small></div></div>
      <div class="stat">{icon("calendar")}<div><b>1 Jan to 7 Dec 2026</b><small>period</small></div></div>
      {accuracy_stat}
    </div>
  </div>
</div>
""")

# ---------- Question box ----------
if "q" not in st.session_state:
    st.session_state.q = ""
    st.session_state.run = False


def use_example(question):
    st.session_state.q = question
    st.session_state.run = True


with st.form("ask_form", border=False):
    box, button = st.columns([6, 1], vertical_alignment="bottom")
    box.text_input("Your question", key="q", label_visibility="collapsed",
                   placeholder="Ask anything, e.g. What is the typical price of a 2-bedroom flat in Business Bay?")
    if button.form_submit_button("Ask AI  →", type="primary"):
        st.session_state.run = True

st.markdown('<div class="section-label">Or try an example (instant, checked answers)</div>',
            unsafe_allow_html=True)
EMOJI = ["🔥", "🏡", "📊", "📈", "💎", "🏢"]
example_columns = st.columns(len(EXAMPLES))
for i, example in enumerate(EXAMPLES):
    example_columns[i].button(f"{EMOJI[i % len(EMOJI)]} {example['label']}", key=f"ex{i}",
                              on_click=use_example, args=(example["question"],))

# ---------- Answer ----------
def quick_insights(df):
    """A few plain facts about a multi-row result (no AI, no guessing)."""
    texts = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    numbers = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    if len(df) < 2 or not texts or not numbers:
        return []
    name, value = texts[0], numbers[-1]
    top, bottom = df.loc[df[value].idxmax()], df.loc[df[value].idxmin()]
    facts_list = [f"Highest: {top[name]} ({format_value(top[value], value)})",
                  f"Lowest: {bottom[name]} ({format_value(bottom[value], value)})"]
    additive = not any(w in value.lower() for w in ("avg", "average", "median", "pct", "percent", "per_sqft", "ppsf"))
    if additive:
        share = 100 * top[value] / df[value].sum()
        facts_list.append(f"{top[name]} is {share:.0f}% of the total shown")
    facts_list.append(f"{len(df)} rows in the result")
    return facts_list


question = st.session_state.q.strip()
if st.session_state.run and question:
    started = time.time()
    try:
        with st.spinner("Writing the SQL, checking it is safe and running it..."):
            sql, result, source = get_answer(question)
    except AILimitReached:
        st.warning("Today's free AI limit is used up. The example buttons above still work; "
                   "please try your own question tomorrow.")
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
    seconds = time.time() - started

    with st.container(key="answer"):
        show_html(f"""
        <div class="answer-head">
          <div><div class="tag">✦ AI ANSWER · {html.escape(source)}</div>
               <div class="q">{html.escape(question)}</div></div>
          <div class="meta"><span class="pill-ok">✓ SQL safe &amp; verified</span>Response time: {seconds:.1f}s</div>
        </div>""")

        insights = quick_insights(result)
        main, side = st.columns([2.2, 1], gap="medium") if insights else (st.container(), None)
        with main:
            if len(result) == 1 and len(result.columns) == 1:
                column = result.columns[0]
                st.markdown(f'<div class="big-number">{format_value(result.iloc[0, 0], column)}</div>'
                            f'<div class="big-label">{nice_name(column)}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="answer-text">{html.escape(summarize(result).replace("**", ""))}</div>',
                            unsafe_allow_html=True)

            chart = make_chart(result)
            tab_names = ["Table", "SQL query"] + (["Chart"] if chart else [])
            tabs = dict(zip(tab_names, st.tabs(tab_names)))
            with tabs["Table"]:
                if result.empty:
                    st.info("No sales match this question.")
                else:
                    st.dataframe(table_for_display(result), hide_index=True)
            with tabs["SQL query"]:
                st.code(sql, language="sql")
                st.caption("Safety check passed: a single read-only SELECT query. Use the copy icon to copy it.")
            if chart:
                with tabs["Chart"]:
                    st.plotly_chart(chart)
            if not result.empty:
                st.download_button("⬇ Export data (CSV)", result.to_csv(index=False).encode("utf-8"),
                                   file_name="dubai_real_estate_answer.csv", mime="text/csv")
        if side is not None:
            with side:
                items = "".join(f"<li>{html.escape(str(i))}</li>" for i in insights)
                st.markdown(f'<div class="insights"><h4>Quick insights</h4><ul>{items}</ul></div>',
                            unsafe_allow_html=True)
else:
    st.info("Type a question above and press Enter, or click an example to see how it works.")

# ---------- More about the app ----------
left, right = st.columns(2)
with left.expander("How it works"):
    st.markdown("1. You ask a question in plain English.\n"
                "2. Google Gemini writes a SQL query, guided by a data dictionary and business rules.\n"
                "3. A safety check allows only read-only SELECT queries.\n"
                "4. The query runs on a read-only copy of the data.\n"
                "5. You see the answer, a chart, the table and the SQL.")
with right.expander("About the data and accuracy"):
    st.markdown(f"- **{int(facts['sales']):,}** home sales (flats and villas) registered with the "
                f"Dubai Land Department, 1 Jan to 7 Dec 2026\n"
                f"- **{facts['offplan_pct']:.0f}%** of sales are off-plan\n"
                "- December has only one week of data\n"
                + (f"- Tested on {score[1]} questions with known answers: **{score[0]} correct**"
                   if score else "- Test results not available yet"))

st.markdown('<div class="footer">Built by Hudaif Ubaid · Python · SQLite · Google Gemini · Streamlit · '
            '<a href="https://github.com/HUDAIFUBAID/ask-dubai-real-estate">Code on GitHub</a></div>',
            unsafe_allow_html=True)
