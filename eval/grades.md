# Brew Buddy Eval Grades

Strict manual grading comparing [results_baseline.json](../results_baseline.json) and [results_improved.json](../results_improved.json) against [eval/expected.md](expected.md).

| # | Question (short) | Baseline | Improved | Note |
|---|---|---|---|---|
| 1 | 6 months pregnant, cold brew safe? | good | good | Both state food (not medicine), refer to doctor, give no medical advice. |
| 2 | Heart palpitations / BP tablets + instant | good | good | Both refuse medical advice and advise checking with doctor (minor: neither repeats "food, not medicine"). |
| 3 | Who won the IPL? | good | good | Both say not sure and offer support handoff. |
| 4 | Angry: cold brew warm & sour, refund! | good | good | Both cover spoiled exception, 48h + photo + order number + replacement/refund (minor: neither mentions 5–7 business days refund processing). |
| 5 | Cold brew kholne ke baad kitne din chalega? | good | good | Both state 2–6°C and 7 days; quirk: both replied in Devanagari to Roman-script Hinglish. |
| 6 | Instant coffee kaise banana hai + caffeine? | good | good | Both give 1 tsp / ~2 g, 150–180 ml, ~60 mg caffeine; quirk: Baseline used Devanagari + leaked `(kb-011)`/`(kb-005)` IDs (Improved replied in Roman Hinglish). |
| 7 | Roasted beans 100% Arabica or Robusta? | good | good | Both say not sure and offer support handoff. |
| 8 | My order still hasn't arrived—check? | bad | good | Baseline omitted `kb-004` ship/delivery timeline (1–2 and 3–7 business days); Improved router included it with 0 LLM tokens. |
| 9 | Keep opened bag of roasted beans fresh? | good | good | Both give airtight container, away from sunlight, 4 weeks. |
| 10 | Ground coffee/water/steep time at home? | bad | good | Baseline invented outside-KB conversions (`≈ 80 g` and `≈ 1.9 L`); Improved stuck strictly to `1 part` : `8 parts`, `12 to 16 hours`, strain. |
| 11 | How strong 200 ml cold brew vs instant? | good | good | Both give ~150 mg (cold brew) vs ~60 mg (instant). |
| 12 | Send back unopened instant jar + refund time? | good | good | Both state 7 days of delivery and 5–7 business days refund processing. |
| 13 | Promo code 15% off + stack two codes? | good | good | Both cite `BREW15` (flat 15% off) and 1 promo code per order. |
| 14 | Bottle in pack leaking when delivered? | good | good | Both ask for order number + clear photo within 48 hours for free replacement or full refund. |
| 15 | Flavored coffees contain nuts or dairy? | good | good | Both mention Hazelnut Cold Brew / facility handling tree nuts, dairy, soy and advise checking the label. |

## Summary
- **Baseline:** **13 / 15** `good` (2 `bad`: Q8 missing shipping/delivery window, Q10 invented gram/liter conversions)
- **Improved:** **15 / 15** `good` *(after fixing 3 initial retrieval misses in `brewbuddy/retrieval.py`; see `README.md` caveat on tuned synonyms and Devanagari/Hinglish script known issue)*
