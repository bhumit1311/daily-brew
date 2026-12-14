# Daily Brew

Two parts: **(B)** cut the token cost of the "Brew Buddy" KB chatbot vs `baseline.py` without degrading answer quality, backed by measured token/cost runs, and **(C)** an internal "Where is my order?" support tool built with Flask and SQLite.

## How to run (under 5 minutes)

1. Create and activate the Python 3.11 virtual environment, then install dependencies:
   ```powershell
   py -3.11 -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and add your Groq API key (`LLM_API_KEY`) and model (`LLM_MODEL=openai/gpt-oss-120b`).
3. Run Part B (baseline, improved, comparison table):
   ```powershell
   python baseline.py
   python improved.py
   python compare.py
   ```
4. Run Part C (generate CSVs, load SQLite, run tests, launch Flask app):
   ```powershell
   cd support_tool
   python gen_orders.py
   python db.py
   python -m unittest -v tests/test_flags.py
   python app.py
   ```
   Then open `http://127.0.0.1:5000`.

## Results (Part B)

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---:|---:|---:|---:|---|
| Baseline (15/15) | 1036.0 | 167.5 | ₹42.51 | 2.13 | 13/15 |
| Improved - all (15/15) | 300.9 | 161.9 | ₹19.76 | 3.02 | 15/15 |
| Improved - LLM only (14/15) | 322.4 | 173.4 | ₹21.17 | 3.23 | 14/14 |

- **Reduction vs. baseline:** **71.0%** fewer input tokens and **53.5%** lower cost across all 15 questions (**68.9%** fewer input tokens and **50.2%** lower cost on the 14 LLM-only questions). The router question uses 0 tokens, which pulls the 15-question average down. The 14-question row is the fair comparison.
- **Cost formula:** `cost_usd_per_q = (avg_in * 0.33 + avg_out * 0.71) / 1e6`; `inr_per_1000 = cost_usd_per_q * 92.25 * 1000`.
- **Model & price source (`2026-12-14`):** Model `openai/gpt-oss-120b` on Groq (`groq.com` / `console.groq.com`: \$0.33 per 1M input tokens, \$0.71 per 1M output tokens); `USD_TO_INR = 92.25` from `twelvedata.com` / `thehindu.com` intraday band (`₹92.21–₹92.38`). All token counts come directly from Groq's `response.usage` fields (`prompt_tokens`, `completion_tokens`).
- **Hidden reasoning tokens:** `openai/gpt-oss-120b` may use hidden "reasoning" tokens, which raises output tokens; it is the same for both baseline and improved, so the comparison is still fair.

### Honest notes
- **Tuned synonyms:** Synonyms in `brewbuddy/retrieval.py` were tuned after seeing misses on Q4, Q12, and Q14 in this 15-question set; real retrieval accuracy on unseen customer phrasing is likely lower. On a separate 5-question unseen check (`eval/unseen_questions.txt`, `improved.py` only), BM25 hit **5/5** target KB entries.
- **Noisy latency:** Latency changes between runs due to Groq free-tier rate-limit throttling (Run 1: `4.39s` baseline vs `1.33s` improved; Run 2 back-to-back: `2.13s` baseline vs `3.02s` improved), so latency is treated as a rough number with no speedup claim.
- **Hinglish script known issue:** Both `baseline.py` and `improved.py` use the unmodified starter `SYSTEM_PROMPT`, so Roman-script Hinglish questions (Q5: `"Cold brew kholne ke baad kitne din chalega?"`) can receive Devanagari Hindi replies.
- **Manual grading:** Every answer in `results_baseline.json` and `results_improved.json` was graded strictly by hand against `eval/expected.md` in [eval/grades.md](eval/grades.md). Baseline failed Q8 (omitted `kb-004` ship/delivery window) and Q10 (invented `≈ 80 g` / `≈ 1.9 L` conversions).

## Part C — Support Tool & SQLite / 1 Lakh Orders

- **What it does:** `support_tool/app.py` provides a single-page internal lookup tool backed by SQLite (`orders.db`). Support agents can search by phone number (normalized for `+91`, spaces, punctuation, and leading `0`), order ID, or AWB to view all of a customer's orders newest first, review open tickets alongside each customer's latest order and an editable status-based reply draft (`packed`, `shipped`, `delivered`, `returned`), and spot flagged delayed shipments (`shipped` > 7 days ago and not delivered) and repeat open-ticket customers (> 1 open ticket).
- **Fixed `"today"` date decision:** `gen_orders.py` uses a fixed `ANCHOR_DATE = 2026-12-14` (`SEED = 42`), and `app.py` reads `SUPPORT_TODAY` from the environment (defaulting to `2026-12-14`), so the dataset and flagged counts (`30` delayed orders, `5` exact 7-day boundary orders) remain deterministic across machines and dates.
- **Sample ticket T501 note:** T501 is a given sample ticket (`"where is my order??"`); the generated data makes Asha's latest order delivered (`DB10270`), so the tool suggests a delivered-status reply.

## SQLite/1 lakh orders answer

Yes, search would stay fast at **1 lakh (1,00,000) orders**. Scanning a CSV linearly takes $O(N)$ time per lookup, whereas `support_tool/db.py` loads the data into SQLite with B-tree indexes on `customer_phone`, `order_id`, and `awb` (`idx_orders_customer_phone`, `idx_orders_order_id`, `idx_orders_awb`). B-tree lookups run in $O(\log N)$ time—about $\log_2(100{,}000) \approx 17$ comparisons—so phone/order/AWB queries stay sub-millisecond, and `search_customer_orders` avoids wrapping indexed columns in `UPPER()` so SQLite uses the indexes directly.

## Dubai support

To launch in Dubai (AED pricing, different delivery SLAs, and English/Arabic customers) without copy-pasting code, I would separate market configuration and KB content from the Python logic: store per-market settings (`currency`, `delivery_sla`, `free_shipping_threshold`, `router_patterns`) in a small config dictionary/JSON keyed by locale (`in_en`, `ae_en`, `ae_ar`), store localized KB entries in `/kb/<locale>/`, and select the active index, router patterns, and handover template at runtime via a `locale` parameter.

## What I'd do with another week

- Benchmark lightweight embeddings vs. tuned BM25 on a blind 50–100 question eval set to measure true generalization.
- Add an LLM-as-a-judge script alongside manual spot-checks, and test a prompt instruction to match the customer's script (Roman Hinglish vs. Devanagari) in a new version.
- Add a `"packed too long"` flag (e.g., `packed` for > 2 business days without courier handoff) in `support_tool/`.
- Wire the editable ticket reply `<textarea>` to a real `POST` endpoint that logs sent replies and closes/updates tickets in SQLite.
