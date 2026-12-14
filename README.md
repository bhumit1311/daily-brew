# Daily Brew

## How to run
TODO

## Results

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---:|---:|---:|---:|---|
| Baseline (15/15) | 1036.0 | 167.5 | ₹42.51 | 2.13 | 13/15 |
| Improved - all (15/15) | 300.9 | 161.9 | ₹19.76 | 3.02 | 15/15 |
| Improved - LLM only (14/15) | 322.4 | 173.4 | ₹21.17 | 3.23 | 14/14 |

- **Reduction vs. baseline:** **71.0%** fewer input tokens and **53.5%** lower cost across all 15 questions (**68.9%** fewer input tokens and **50.2%** lower cost on the 14 LLM-only questions).
- **Cost formula:** `cost_usd_per_q = (avg_in * 0.33 + avg_out * 0.71) / 1e6`; `inr_per_1000 = cost_usd_per_q * 92.25 * 1000` (Groq `openai/gpt-oss-120b` at \$0.33/1M input and \$0.71/1M output from `groq.com` on `2026-12-14`, `USD_TO_INR = 92.25`). Token counts come directly from Groq's `response.usage` (`prompt_tokens`, `completion_tokens`).
- **Latency note:** Latency changes between runs, treat it as a rough number (rate-limit throttling spikes per-call latency depending on request spacing: run 1 was `4.39s` baseline vs `1.33s` improved; run 2 back-to-back was `2.13s` baseline vs `3.02s` improved).
- **Grades:** See [eval/grades.md](eval/grades.md). Baseline missed Q8 (omitted shipping/delivery window) and Q10 (invented gram/liter conversions).
- **Generalization caveat:** Synonyms in `brewbuddy/retrieval.py` were tuned after seeing misses on this 15-question eval set; real accuracy on unseen questions is likely lower. On a separate 5-question unseen check (`eval/unseen_questions.txt`, `improved.py` only), BM25 retrieval hit **5/5** target KB entries.
- **Known issue (Hinglish script):** Both `baseline.py` and `improved.py` use the unmodified starter `SYSTEM_PROMPT`, so Roman-script Hinglish questions (e.g. `"Cold brew kholne ke baad kitne din chalega?"`) are sometimes answered in Devanagari Hindi script.

## What I'd do with another week
TODO

## Dubai support
TODO

## SQLite/1 lakh orders answer
TODO
