# AI Notes

## 3 places the AI got it wrong

1. **Jinja `order.items` bug in `support_tool/app.py`**
   - The AI wrote `{{ o.items }}` in the Flask HTML template and claimed it worked after seeing `HTTP 200` in `app.test_client()`.
   - When I checked the rendered HTML, the Items column showed `<built-in method items of dict object at 0x...>` because Python dict's `.items()` method wins over the `"items"` key in Jinja dot lookup.
   - I switched all three template places to `{{ o['items'] }}` and added `test_rendered_page_shows_items_not_dict_method` so any `<built-in method` output fails the tests.

2. **BM25 stopwords beating domain words in `brewbuddy/retrieval.py`**
   - The AI tokenized queries without removing common stopwords (`i`, `me`, `my`, `one`, `it`, `in`, `give`), so short KB files (`kb-003` matching `"give"`, `kb-005` matching `"one"`, `kb-007` matching `"it"`/`"in"`) ranked above the real answers.
   - I caught this by reading `retrieved_ids` after running `improved.py` and seeing misses on Q4 (`kb-014`), Q12 (`kb-006`), and Q14 (`kb-014`).
   - I added `_STOPWORDS` filtering in `_tokenize` and expanded the plain synonym dict (`send back`, `money back`, `warm`, `sour`, `delivered`, `leaking`), after which all 12 KB-answerable eval questions retrieved their target entry.

3. **Date-drifting and mismatched synthetic data in `support_tool/gen_orders.py`**
   - The AI anchored order dates to `datetime.now()`, generated `121` delayed shipments, paired tickets with random messages unrelated to order status, and added newer `shipped` orders for Meera S (`9876500033`) that hid her `returned` sample order `DB10234` on `T502`.
   - I spotted this when reviewing the page, the wall of red rows, and `T502`'s reply draft.
   - I locked `ANCHOR_DATE = 2026-12-14` (`SUPPORT_TODAY` env var in `app.py`), cut delayed rows to `30` (with `5` exact 7-day boundary rows), kept `DB10234` as Meera's latest order, and matched generated ticket messages to each customer's latest order status.

## 1 decision I made against the AI

- **Chose `openai/gpt-oss-120b` over the AI's suggested `llama-3.3-70b-versatile` (logged in `ai-logs/session-01.jsonl`):**
  - After `llama-3.1-8b-instant` failed with `404 model_not_found`, the AI put `llama-3.3-70b-versatile` in `.env.example` and suggested switching `.env` to it.
  - I rejected `llama-3.3-70b-versatile` and told the AI to use `gpt-oss-120b` (`openai/gpt-oss-120b`) instead, because `llama-3.3-70b-versatile` was not enabled on my Groq key while `openai/gpt-oss-120b` was available in Groq's `/models` list and worked end-to-end.
