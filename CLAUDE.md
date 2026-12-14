# Daily Brew take-home

## What this is
Two parts: (B) cut the cost of the "Brew Buddy" chatbot vs baseline.py without
worse answers, with measured proof. (C) an internal "Where is my order?"
support tool.

## Structure
KB files in /kb, eval in /eval, chatbot modules in /brewbuddy, Part C in
/support_tool, AI session logs in /ai-logs.

## How to run
pip install -r requirements.txt; copy .env.example to .env and add the key
python baseline.py ; python improved.py ; python compare.py
cd support_tool && python gen_orders.py && python app.py

## Rules
- Do NOT rewrite baseline.py; only implement call_llm in brewbuddy/llm.py.
- Token counts must come from the provider's usage field, never estimated.
- Never commit .env or API keys.
- Answers only from the KB. No medical advice. Unknown means offer support handoff.
- Keep code simple and commented; I must be able to explain every line.
- Python 3.11, Flask, SQLite, rank_bm25. No extra frameworks.
- Before claiming something works, run it and show the output.
- Never fabricate results or grades.
