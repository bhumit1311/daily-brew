"""Compare baseline vs. improved Brew Buddy runs on tokens, latency, cost, and grades."""

import json
from pathlib import Path
import sys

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


def load_grades(path: Path, expected_count: int) -> list[dict]:
    """Parse Baseline and Improved grades from the markdown table in eval/grades.md."""
    if not path.exists():
        raise ValueError(f"Grades file not found: {path}")

    lines = path.read_text(encoding="utf-8").splitlines()
    base_col = None
    imp_col = None
    parsed = []

    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        lower_cells = [c.lower() for c in cells]

        # Locate the Baseline and Improved columns from the header row.
        if base_col is None:
            if "baseline" in lower_cells and "improved" in lower_cells:
                base_col = lower_cells.index("baseline")
                imp_col = lower_cells.index("improved")
            continue

        # Skip the markdown separator row (e.g. |---|---|...).
        if all(set(c) <= {"-", ":"} for c in cells if c):
            continue

        # Parse numbered question rows.
        if cells[0].isdigit():
            if len(cells) <= max(base_col, imp_col):
                raise ValueError(f"Malformed row in {path}: {stripped}")
            b_grade = cells[base_col].lower()
            i_grade = cells[imp_col].lower()
            if b_grade not in ("good", "bad") or i_grade not in ("good", "bad"):
                raise ValueError(
                    f"Invalid grade on row {cells[0]} in {path}: baseline={b_grade!r}, improved={i_grade!r}"
                )
            parsed.append({"num": int(cells[0]), "baseline": b_grade, "improved": i_grade})

    if base_col is None or imp_col is None:
        raise ValueError(f"Missing Baseline/Improved table header in {path}")
    if len(parsed) != expected_count:
        raise ValueError(
            f"Expected {expected_count} graded rows in {path}, found {len(parsed)}"
        )
    return parsed


def main() -> None:
    baseline_rows = json.load(open("results_baseline.json", encoding="utf-8"))
    improved_all = json.load(open("results_improved.json", encoding="utf-8"))
    improved_llm = [r for r in improved_all if r.get("used_llm")]

    try:
        grades = load_grades(Path("eval/grades.md"), expected_count=len(improved_all))
    except ValueError as err:
        print(f"Error reading grades: {err}", file=sys.stderr)
        sys.exit(1)

    baseline_good = sum(1 for g in grades if g["baseline"] == "good")
    improved_good = sum(1 for g in grades if g["improved"] == "good")
    # Exclude router-handled rows (used_llm=False) for the LLM-only row.
    improved_llm_good = sum(
        1 for row, g in zip(improved_all, grades) if row.get("used_llm") and g["improved"] == "good"
    )

    base = summarize(baseline_rows)
    imp_all = summarize(improved_all)
    imp_llm = summarize(improved_llm)

    table_rows = [
        ("Baseline (15/15)", base, f"{baseline_good}/{len(grades)}"),
        ("Improved - all (15/15)", imp_all, f"{improved_good}/{len(grades)}"),
        ("Improved - LLM only (14/15)", imp_llm, f"{improved_llm_good}/{len(improved_llm)}"),
    ]

    print("| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (INR) | Avg latency (s) | Good answers /15 |")
    print("|---|---:|---:|---:|---:|---|")
    for label, s, score in table_rows:
        print(
            f"| {label} | {s['avg_in']:.1f} | {s['avg_out']:.1f} | "
            f"₹{s['inr_per_1000']:.2f} | {s['avg_lat']:.2f} | {score} |"
        )

    print()
    print(f"Input token reduction vs baseline (all 15): {pct_reduction(base['avg_in'], imp_all['avg_in']):.1f}%")
    print(f"Input token reduction vs baseline (LLM-only 14): {pct_reduction(base['avg_in'], imp_llm['avg_in']):.1f}%")
    print(f"Cost reduction vs baseline (all 15): {pct_reduction(base['inr_per_1000'], imp_all['inr_per_1000']):.1f}%")
    print(f"Cost reduction vs baseline (LLM-only 14): {pct_reduction(base['inr_per_1000'], imp_llm['inr_per_1000']):.1f}%")


if __name__ == "__main__":
    main()
