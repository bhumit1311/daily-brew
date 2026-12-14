# AI Notes

## 3 places the AI got it wrong

1. **Jinja `order.items` bug in `support_tool/app.py`**
   - **What the AI did:** Used `{{ o.items }}` in the Flask HTML template and declared it working after checking `HTTP 200` with `app.test_client()`.
   - **How it was noticed:** In the browser, the Items column rendered `<built-in method items of dict object at 0x...>` because Python dict's `.items()` method shadows the `"items"` key in Jinja attribute lookup.
   - **What was changed:** Replaced `o.items` with `o['items']` in all three template spots (search table, flagged table, open-ticket summary) and added `test_rendered_page_shows_items_not_dict_method` to fail if `<built-in method` appears.

2. **BM25 stopwords drowning out domain keywords in `brewbuddy/retrieval.py`**
   - **What the AI did:** Tokenized queries with a plain regex without filtering common English stopwords (`i`, `me`, `my`, `one`, `it`, `in`, `give`), so short KB files (`kb-003` matching `"give"`, `kb-005` matching `"one"`, `kb-007` matching `"it"`/`"in"`) outranked the real answers.
   - **How it was noticed:** Inspected `retrieved_ids` and BM25 scores after running `improved.py`, seeing misses on Q4 (`kb-014`), Q12 (`kb-006`), and Q14 (`kb-014`).
   - **What was changed:** Added `_STOPWORDS` filtering in `_tokenize` and expanded the plain synonym dictionary (`send back`, `money back`, `warm`, `sour`, `delivered`, `leaking`), restoring retrieval hits across all 12 KB-answerable eval questions.

3. **Date-drifting and mismatched synthetic data in `support_tool/gen_orders.py`**
   - **What the AI did:** Anchored order timestamps to `datetime.now()`, generated `121` delayed shipments, randomly assigned ticket messages that didn't match the customer's latest order status, and gave Meera S (`9876500033`) newer `shipped` orders that buried her `returned` sample order `DB10234` on `T502`.
   - **How it was noticed:** Checked the rendered page, delayed counts, and open ticket `T502` against the sample data.
   - **What was changed:** Locked `ANCHOR_DATE = 2026-12-14` (`SUPPORT_TODAY` env var in `app.py`), reduced delayed shipments to `30` (with `5` exact 7-day boundary rows), reserved Meera S's latest order as `DB10234` (`returned`), and generated ticket messages matching each customer's latest order status.

## 1 decision I made against the AI

- **Refused to ship unverified metrics/defaults and required deterministic data + an unseen check:**
  - **What the AI did:** Initially accepted `datetime.now()` with `121` delayed rows and treated the post-tuning `15/15` BM25 retrieval score on the eval set as sufficient.
  - **How it was noticed:** A page full of 121 red rows looked fake and changed every day, and tuning synonyms on the exact 15 test questions risked overfitting.
  - **What was changed:** Enforced a fixed `2026-12-14` anchor date, capped delayed rows to ~`30`, added a separate 5-question unseen check (`eval/unseen_questions.txt`), and documented both the synonym-tuning caveat and the Roman-Hinglish Devanagari issue honestly in `README.md` without modifying `baseline.py`.
