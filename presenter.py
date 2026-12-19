# presenter.py - turns a result table into a short sentence and picks a chart.
# No AI here: plain rules, so it is fast, free and always the same.

import numbers
import pandas as pd

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def nice_name(column):
    """'avg_price_aed' -> 'Avg price (AED)' for display."""
    words = column.replace("_", " ").strip().split()
    words = ["(AED)" if w.lower() == "aed" else w for w in words]
    return " ".join(words).capitalize().replace("(aed)", "(AED)")


def format_value(value, column=""):
    """12875 -> '12,875'; 3340000 with 'aed' in the column -> 'AED 3,340,000'."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "-"
    if isinstance(value, numbers.Number) and not isinstance(value, bool):
        text = f"{value:,.0f}" if abs(value) >= 100 else f"{value:,.1f}"
        if "aed" in column.lower() or "price" in column.lower():
            return "AED " + text
        if "pct" in column.lower() or "percent" in column.lower():
            return text + "%"
        return text
    return str(value)


def text_and_number_columns(df):
    """Split columns into text ones (names) and number ones (values)."""
    numbers = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    texts = [c for c in df.columns if c not in numbers]
    return texts, numbers


def summarize(df):
    """One plain sentence describing the result."""
    if df.empty:
        return "No sales match this question."
    texts, numbers = text_and_number_columns(df)
    if len(df) == 1 and len(df.columns) == 1:
        column = df.columns[0]
        return f"**{nice_name(column)}: {format_value(df.iloc[0, 0], column)}**"
    if texts and numbers:
        name, value_col = texts[0], numbers[-1]
        label = nice_name(value_col).lower()
        if len(df) == 1:                                   # one answer, e.g. a month
            first = df.iloc[0]
            return f"**{first[name]}**: **{format_value(first[value_col], value_col)}** ({label})"
        if set(df[name].astype(str)) <= set(MONTHS):       # a monthly series
            return (f"{len(df)} months shown, from {df[name].iloc[0]} to {df[name].iloc[-1]}. "
                    f"See the chart for the trend.")
        first = df.iloc[0]
        return (f"Top result: **{first[name]}** with **{format_value(first[value_col], value_col)}** "
                f"({label}). {len(df)} rows in total.")
    return f"{len(df)} rows found."


def pick_chart(df):
    """Decide which chart suits the result. Returns None when a chart
    would not help (a single number, or no name + number pair).
    Otherwise returns (kind, name_column, value_column)."""
    if len(df) < 2:
        return None
    texts, numbers = text_and_number_columns(df)
    if not texts or not numbers:
        return None
    name_col, value_col = texts[0], numbers[-1]
    if set(df[name_col].astype(str)) <= set(MONTHS):
        return ("line", name_col, value_col)      # months: show the trend
    if len(df) <= 25:
        return ("bar", name_col, value_col)       # categories: compare them
    return None
