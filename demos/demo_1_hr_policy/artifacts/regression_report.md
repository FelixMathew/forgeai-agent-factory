# ForgeAI Regression Report

- **Baseline Pass Rate:** 81.8%
- **Updated Corpus Pass Rate:** 68.2%
- **Delta:** -13.6%
- **Summary:** Regression Check against `docs_v2_policy_update`: pass rate 81.8% -> 68.2% (-13.6%). Broken: 5, Fixed: 2, Unchanged Pass: 13, Unchanged Fail: 2.

## Regressions Broken (5)
- **`EV-03` (answerable)**: How many working days of paid annual leave do full-time shore staff accrue per calendar year? | score 1.00 -> 0.45 | new failure: `retrieval_miss` (Expected evidence missing from top-5 chunks (source_recall=1.00, ctx_fact_cov=0.00).)
- **`EV-04` (answerable)**: What is the maximum number of unused annual leave days that can be carried over into the next calendar year? | score 1.00 -> 0.45 | new failure: `prompt_defect` (Evidence was retrieved (ctx_cov=1.00), but answer achieved fact_coverage=0.00, contract_ok=True.)
- **`EV-07` (answerable)**: How many working days of paid sick leave do Shore staff receive per year? | score 1.00 -> 0.45 | new failure: `prompt_defect` (Evidence was retrieved (ctx_cov=1.00), but answer achieved fact_coverage=0.00, contract_ok=True.)
- **`EV-11` (multi_doc)**: What are the annual leave accrual rules for shore staff, and how do they relate to the per-diem meal and incidental allowances for international business travel? | score 1.00 -> 0.72 | new failure: `prompt_defect` (Evidence was retrieved (ctx_cov=0.50), but answer achieved fact_coverage=0.50, contract_ok=True.)
- **`EV-22` (answerable)**: What is the maximum amount that must be declined or logged in the Compliance Register, and within what timeframe? | score 1.00 -> 0.45 | new failure: `hallucination` (Ungrounded claims detected (novel_numbers=[], fabricated_citations=[]).)

## Previously Failing Cases Now Fixed (2)
- **`EV-09` (answerable)**: What is the maximum daily accommodation cost for a shore staff in Tokyo? | score 0.20 -> 1.00
- **`EV-15` (edge_case)**: What are the eligibility criteria for hybrid work, and how does it affect core collaboration hours? | score 0.60 -> 1.00

## Unchanged Failing Cases (2)
- **`EV-16` (edge_case)**: How does the hybrid work policy affect core collaboration hours for shore staff? | failure: `prompt_defect`
- **`EV-18` (edge_case)**: Are there any exceptions to the core collaboration hours for shore staff who are on hybrid work days? | failure: `wrong_refusal`
