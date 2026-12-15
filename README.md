# Daily Brew

Two parts: **(B)** cut the token cost of the "Brew Buddy" KB chatbot vs `baseline.py` without worse answers, with measured proof, and **(C)** an internal "Where is my order?" support tool built with Flask and SQLite.

## How to run (under 5 minutes)

1. Create and activate the Python 3.11 virtual environment, then install dependencies:
   - **Windows (PowerShell):**
     ```powershell
     py -3.11 -m venv venv
     .\venv\Scripts\Activate.ps1
     pip install -r requirements.txt
     ```
   - **macOS / Linux:**
     ```bash
     python3.11 -m venv venv
     source venv/bin/activate
     pip install -r requirements.txt
     ```
2. Copy `.env.example` to `.env` and add your Groq API key (`LLM_API_KEY`) and `LLM_MODEL=openai/gpt-oss-120b`.
3. Run Part B (baseline, improved, comparison table):
   ```powershell
   python baseline.py
   python improved.py
   python compare.py
   ```
4. Run Part C (generate CSVs, load SQLite, run tests, launch local demo app):
   ```powershell
   cd support_tool
   python gen_orders.py
   python db.py
   python -m unittest -v tests/test_flags.py
   python bench_100k.py   # optional: 1 lakh order benchmark in a temp DB
   python app.py
   ```
   Then open `http://127.0.0.1:5000`.

## Results (Part B)

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---:|---:|---:|---:|---|
| Baseline (15/15) | 1036.0 | 167.5 | ₹42.51 | 2.13 | 11/15 |
| Improved - all (15/15) | 300.9 | 161.9 | ₹19.76 | 3.02 | 13/15 |
| Improved - LLM only (14/15) | 322.4 | 173.4 | ₹21.17 | 3.23 | 12/14 |

- **Reduction vs. baseline:** **71.0%** fewer input tokens and **53.5%** lower cost across all 15 questions (**68.9%** fewer input tokens and **50.2%** lower cost on the 14 LLM-only questions). The router question uses 0 tokens, which pulls the 15-question average down. The 14-question row is the fair comparison.
- **Cost formula:** `cost_usd_per_q = (avg_in * 0.33 + avg_out * 0.71) / 1e6`; `inr_per_1000 = cost_usd_per_q * 92.25 * 1000`.
- **Model & price source (`2026-12-14`):** Model `openai/gpt-oss-120b` on Groq (`groq.com` / `console.groq.com`: \$0.33 per 1M input tokens, \$0.71 per 1M output tokens); `USD_TO_INR = 92.25` from `twelvedata.com` / `thehindu.com` intraday band (`₹92.21–₹92.38`). All token counts come directly from Groq's `response.usage` fields (`prompt_tokens`, `completion_tokens`).
- **Hidden reasoning tokens:** `openai/gpt-oss-120b` may use hidden "reasoning" tokens, which raises output tokens; it is the same for both baseline and improved, so the comparison is still fair.

### Honest notes
- **Tuned synonyms:** Synonyms in `brewbuddy/retrieval.py` were tuned after seeing misses on Q4, Q12, and Q14 in this 15-question set; real retrieval accuracy on unseen customer phrasing is likely lower. On a separate 5-question unseen check (`eval/unseen_questions.txt`, `improved.py` only), BM25 hit **5/5** target KB entries.
- **Noisy latency:** Latency changes between runs due to Groq free-tier rate-limit throttling (Run 1: `4.39s` baseline vs `1.33s` improved; Run 2 back-to-back: `2.13s` baseline vs `3.02s` improved), so latency is treated as a rough number with no speedup claim.
- **Hinglish script known issue:** Both `baseline.py` and `improved.py` use the unmodified starter `SYSTEM_PROMPT`, so Roman-script Hinglish questions (Q5: `"Cold brew kholne ke baad kitne din chalega?"`) can receive Devanagari Hindi replies.
- **Narrow router phrasing:** `brewbuddy/router.py` uses narrow patterns, so phrasings like `"my order is late"`, `"where is my parcel?"`, or `"order nahi aaya"` fall through to the LLM (still safe because `kb-004` answers them, just costs tokens).
- **Strict grading:** Every answer in `results_baseline.json` and `results_improved.json` was graded strictly against every requirement in `eval/expected.md` ([eval/grades.md](eval/grades.md)): baseline **11/15**, improved **13/15** (no worse than baseline). Both missed Q2 (`"food, not medicine"`) and Q4 (`5–7 business days`); baseline also missed Q8 (timeline) and Q10 (invented `≈ 80 g` / `≈ 1.9 L` conversions).

## Part C — Support Tool & SQLite / 1 Lakh Orders

- **What it does:** `support_tool/app.py` (for local demo use, `debug=False`) provides a single-page internal lookup tool backed by SQLite (`orders.db`). Agents can search by phone (normalized for `+91`, spaces, punctuation, and leading `0`), order ID, or AWB to view all of a customer's orders newest first, review open tickets alongside each customer's latest order and an editable status-based reply draft (`packed`, `shipped`, `delivered`, `returned`), and see flags for delayed shipments and repeat open-ticket customers (`>1` open ticket).
- **Delayed flag assumption:** `"Shipped > 7 days"` is measured from `created_at` because `orders.csv` does not have a `shipped_at` column.
- **Fixed `"today"` date decision:** `gen_orders.py` uses a fixed `ANCHOR_DATE = 2026-12-14` (`SEED = 42`), and `app.py` reads `SUPPORT_TODAY` from the environment (defaulting to `2026-12-14`), so the dataset and flagged counts (`30` delayed orders, `5` exact 7-day boundary orders) remain deterministic across machines and dates.
- **Sample ticket T501 note:** `T501` is a given sample ticket (`"where is my order??"`); the generated data makes Asha's latest order `delivered` (`DB10270`), so the tool suggests a delivered-status reply.
- **Security & deployment scope:** This is a local demo for an internal tool, with no login and no HTTPS, bound to 127.0.0.1 only; a real deployment would sit behind company SSO and save ticket drafts in the database.

## SQLite/1 lakh orders answer

Search stays fast at **1 lakh (1,00,000) orders** because `support_tool/db.py` creates B-tree indexes on `customer_phone`, `order_id`, and `awb` (`idx_orders_customer_phone`, `idx_orders_order_id`, `idx_orders_awb`), turning `search_customer_orders` into an $O(\log N)$ lookup (~17 comparisons) instead of a linear CSV scan. Measured on my laptop with `support_tool/bench_100k.py` (100,000 orders, 60 open tickets in a temp DB on synthetic data with about 10% delayed orders, 3 warm-up calls each), indexed search averaged **4.18 ms** by phone (`min 2.82 ms`, `max 7.15 ms`), **7.32 ms** by order ID (`min 2.71 ms`, `max 13.22 ms`), and **3.36 ms** by AWB (`min 1.15 ms`, `max 12.49 ms`). On the same run, `get_open_tickets_with_context` averaged **103.4 ms** (`min 92.4 ms`, `max 116.3 ms`) with SQL queries, compared to **786–853 ms** measured earlier, before the SQL change (when all orders were loaded into Python). Run-to-run variation on my laptop is large (earlier loaded runs reached ~2.2 s before the SQL change), so treat the ratio as indicative.

## Dubai support

To support Dubai (AED prices, different delivery times, and English/Arabic customers) without copy-pasting the whole codebase, I'd keep one shared chatbot and pull country details out into a small config file per market (`in_en`, `ae_en`, `ae_ar`)—storing currency, delivery SLAs, and which `/kb/<locale>/` folder to index—then pass `locale` into retrieval and the order-status handover message.

## What I'd do with another week

- Limit the flagged-orders table to the first 50 rows with a total count.
- Always include `kb-003` (`health-safety`) whenever medical/health words appear (`kb-003` ranked only 3rd on the pregnancy question Q1, so a slightly different phrasing could drop it out of top 3).
- Benchmark lightweight embeddings vs. tuned BM25 on a blind 50–100 question eval set, add an LLM-as-a-judge pass, and test a script-matching prompt rule for Roman Hinglish in a new version.
- Add a `"packed too long"` flag (e.g., `packed` for > 2 business days) and wire the ticket reply `<textarea>` to a real `POST` endpoint that saves replies and updates ticket status in SQLite.
