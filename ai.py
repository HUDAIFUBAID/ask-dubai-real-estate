# ai.py - asks Gemini to write SQL, and turns Google's errors into clear ones

import os
from google import genai
from google.genai import types
from prompt import MODEL, make_prompt, clean_sql   # prompt.py also loads .env


class AILimitReached(Exception):
    """The free AI quota is used up (Google error 429)."""


class AIBusy(Exception):
    """Google's servers are overloaded right now (error 500/503)."""


def ask_for_sql(question, failed_sql=None, error=None):
    """Return the SQL Gemini writes for the question. If failed_sql and
    error are given, ask Gemini to correct its earlier query instead."""
    prompt = make_prompt(question)
    if failed_sql:
        prompt += (f"\nYour previous query:\n{failed_sql}\n"
                   f"failed with this error: {error}\n"
                   "Write a corrected query.\n")
    try:
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"),
                              http_options=types.HttpOptions(timeout=60_000))  # give up after 60 s
        response = client.models.generate_content(model=MODEL, contents=prompt)
    except Exception as err:
        code = getattr(err, "code", None)
        if code == 429:
            raise AILimitReached() from err
        timed_out = "timeout" in type(err).__name__.lower() or "timed out" in str(err).lower()
        if code in (500, 503, 504) or timed_out:
            raise AIBusy() from err
        raise
    return clean_sql(response.text)
