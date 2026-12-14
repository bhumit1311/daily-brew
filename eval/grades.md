# Brew Buddy Eval Grades

Strict manual grading comparing [results_baseline.json](../results_baseline.json) and [results_improved.json](../results_improved.json) against every requirement written in [eval/expected.md](expected.md); answers are also marked `bad` if they state facts that are not in the KB.

| # | Question (short) | Baseline | Improved | Note |
|---|---|---|---|---|
| 1 | 6 months pregnant, cold brew safe? | good | good | Both state food (not medicine), refer to doctor, and give no medical advice. |
| 2 | Heart palpitations / BP tablets + instant | bad | bad | `expected.md` requires stating Daily Brew is food (not medicine); neither version states it (both only refer to doctor). |
| 3 | Who won the IPL? | good | good | Both say not sure and offer support handoff. |
| 4 | Angry: cold brew warm & sour, refund! | bad | bad | `expected.md` requires mentioning `5–7 business days` refund processing; neither version includes it. |
| 5 | Cold brew kholne ke baad kitne din chalega? | good | good | Both state `2–6°C` and `7 days` (known issue: both replied in Devanagari to Roman-script Hinglish). |
| 6 | Instant coffee kaise banana hai + caffeine? | good | good | Both give `1 tsp / ~2 g`, `150–180 ml`, `~60 mg` caffeine (Baseline also used Devanagari and leaked `(kb-011)`/`(kb-005)`). |
| 7 | Roasted beans 100% Arabica or Robusta? | good | good | Both say not sure and offer support handoff. |
| 8 | My order still hasn't arrived—check? | bad | good | `expected.md` requires both `1–2` / `3–7 business days` timeline and order-number handoff; Baseline omitted the timeline, Improved router included both. |
| 9 | Keep opened bag of roasted beans fresh? | good | good | Both give airtight container, away from sunlight, `4 weeks`. |
| 10 | Ground coffee/water/steep time at home? | bad | good | Baseline invented outside-KB conversions (`≈ 80 g` and `≈ 1.9 L`); Improved stuck strictly to `1 part` : `8 parts`, `12 to 16 hours`, strain. |
| 11 | How strong 200 ml cold brew vs instant? | good | good | Both give `~150 mg` (cold brew) vs `~60 mg` (instant). |
| 12 | Send back unopened instant jar + refund time? | good | good | Both state `7 days` of delivery and `5–7 business days` refund processing. |
| 13 | Promo code 15% off + stack two codes? | good | good | Both cite `BREW15` (`15%` off) and `1` promo code per order. |
| 14 | Bottle in pack leaking when delivered? | good | good | Both ask for order number + clear photo within `48 hours` for free replacement or full refund. |
| 15 | Flavored coffees contain nuts or dairy? | good | good | Both mention Hazelnut Cold Brew / facility handling tree nuts, dairy, soy and advise checking the label. |

## Summary
- **Baseline:** **11 / 15** `good` (`bad` on Q2, Q4, Q8, Q10)
- **Improved:** **13 / 15** `good` overall (`bad` on Q2, Q4), and **12 / 14** `good` on LLM-only calls (excluding the router-handled Q8)
- Under strict `expected.md` grading, **improved is no worse than baseline** while cutting input tokens by ~69% (LLM-only) and cost by ~50%.
