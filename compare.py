"""Compare baseline vs. improved Brew Buddy runs on tokens, latency, and cost."""

import json

# Source: groq.com / console.groq.com model pricing for openai/gpt-oss-120b (checked 2026-12-14)
INPUT_PRICE_PER_M_USD = 0.33
# Source: groq.com / console.groq.com model pricing for openai/gpt-oss-120b (checked 2026-12-14)
OUTPUT_PRICE_PER_M_USD = 0.71
# Source: twelvedata.com / thehindu.com USD-INR intraday rate ₹92.21–₹92.38 (checked 2026-12-14)
USD_TO_INR = 92.25


def summarize(rows: list[dict]) -> dict:
    """Compute average tokens, latency, and INR cost per 1,000 questions."""
    n = len(rows)
    avg_in = sum(r["input_tokens"] for r in rows) / n
    avg_out = sum(r["output_tokens"] for r in rows) / n
    avg_lat = sum(r["latency_s"] for r in rows) / n
    cost_usd_per_q = (avg_in * INPUT_PRICE_PER_M_USD + avg_out * OUTPUT_PRICE_PER_M_USD) / 1e6
    inr_per_1000 = cost_usd_per_q * USD_TO_INR * 1000
    return {
        "n": n,
        "avg_in": avg_in,
        "avg_out": avg_out,
        "avg_lat": avg_lat,
        "inr_per_1000": inr_per_1000,
    }


def pct_reduction(base_val: float, new_val: float) -> float:
    """Return percentage reduction from base_val to new_val."""
    return ((base_val - new_val) / base_val) * 100


def main() -> None:
    baseline_rows = json.load(open("results_baseline.json", encoding="utf-8"))
    improved_all = json.load(open("results_improved.json", encoding="utf-8"))
    improved_llm = [r for r in improved_all if r.get("used_llm")]

    base = summarize(baseline_rows)
    imp_all = summarize(improved_all)
    imp_llm = summarize(improved_llm)

    table_rows = [
        ("Baseline (15/15)", base),
        ("Improved - all (15/15)", imp_all),
        ("Improved - LLM only (14/15)", imp_llm),
    ]

    print("| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (INR) | Avg latency (s) | Good answers /15 |")
    print("|---|---:|---:|---:|---:|---|")
    for label, s in table_rows:
        print(
            f"| {label} | {s['avg_in']:.1f} | {s['avg_out']:.1f} | "
            f"₹{s['inr_per_1000']:.2f} | {s['avg_lat']:.2f} |  |"
        )

    print()
    print(f"Input token reduction vs baseline (all 15): {pct_reduction(base['avg_in'], imp_all['avg_in']):.1f}%")
    print(f"Input token reduction vs baseline (LLM-only 14): {pct_reduction(base['avg_in'], imp_llm['avg_in']):.1f}%")
    print(f"Cost reduction vs baseline (all 15): {pct_reduction(base['inr_per_1000'], imp_all['inr_per_1000']):.1f}%")
    print(f"Cost reduction vs baseline (LLM-only 14): {pct_reduction(base['inr_per_1000'], imp_llm['inr_per_1000']):.1f}%")


if __name__ == "__main__":
    main()
