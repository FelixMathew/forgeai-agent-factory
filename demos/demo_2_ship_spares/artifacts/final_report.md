# ForgeAI Honest Quality Report — ShipSparesProcurementAssistant

## 1. Executive Summary
- **Brief:** I need a ship-spares procurement assistant for vessel superintendents that looks up part specifications, unit prices, stock, and minimum order quantities from our spare parts catalogue CSV, applies supplier contract terms (volume discounts, express freight surcharges, hazmat/certification fees, warranty rules) from supplier PDFs, and accurately calculates total order quotes.
- **Delivered Agent ID / Version:** `shipsparesprocurementassista-09beae` (`v0.2.0`, prompt strategy: `structured_analyst`)
- **Final Pass Rate:** **59.1%** (13/22 cases passed)
- **Mean Composite Score:** **0.819**
- **Grounding Rate:** 81.8% | **Refusal Accuracy:** 95.5% | **Contract Compliance:** 90.9%
- **Budget Usage:** 341,044/350,000 tokens | 964.0s/1800s | 192 LLM calls
- **Budget / Stop Note:** Early stop: remaining token/time budget < 12%.

## 2. Tool Registry Selection Audit
| Tool | Attached | Rationale & Evidence |
|---|---|---|
| `csv_lookup` | `True` | The brief requires looking up, filtering, comparing, or aggregating tabular rows from the spares_catalogue.csv file. (The CSV file contains part specifications, unit prices, stock, and minimum order quantities, which aligns with the requirements for the ship-spares procurement assistant.) |
| `calculator` | `True` | The brief involves multi-item totals, discounts, budgets, cost estimates, allowances, percentages, or numeric calculations, such as applying supplier contract terms and calculating total order quotes. (The tool is suitable for handling discounts, unit prices, and other numeric calculations required for the ship-spares procurement assistant.) |
| `open_meteo` | `False` | Rejected by Tool Defect Guard: no weather/meteorological requirement found in brief or scope. (0 weather keyword signals in brief/scope.) |
| `current_date` | `False` | Rejected by Tool Defect Guard: brief/scope do not ask for today's date, live ETAs, or current-date calculations. (0 current-date/ETA signals in brief/scope.) |

## 3. Prompt Tournament Comparison (Position-Swapped Pairwise + Eval Subset)
| Strategy | Pass Rate | Mean Score | Pairwise Wins | Ties | Position Consistency |
|---|---:|---:|---:|---:|---:|
| `structured_analyst` | 50.0% | 0.737 | 0 | 1 | 50.0% |
| `initial_synthesized` | 50.0% | 0.656 | 1 | 1 | 50.0% |
| `strict_extractive` | 50.0% | 0.650 | 0 | 0 | 50.0% |

## 4. Per-Iteration Scorecard
# Per-Iteration Quality Scorecard

| Iteration | Label | Pass Rate | Mean Score | Grounding | Refusal Acc | Contract Ok | Failures (R / P / H / W) | Tokens | Mean Latency |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| 0 | `initial_baseline` | 45.5% (10/22) | 0.764 | 81.8% | 95.5% | 90.9% | 0 / 7 / 4 / 1 | 63,787 | 7.21s |
| 1 | `iter_1_prompt_defect` | 54.5% (12/22) | 0.780 | 81.8% | 100.0% | 95.5% | 0 / 6 / 4 / 0 | 48,935 | 5.39s |
| 2 | `iter_2_hallucination` | 59.1% (13/22) | 0.819 | 81.8% | 95.5% | 90.9% | 0 / 4 / 4 / 1 | 52,246 | 5.82s |

_Failure legend: R = retrieval_miss, P = prompt_defect, H = hallucination, W = wrong_refusal._

## 5. Critic-Optimizer Change History
# Critic-Optimizer Iteration Log

## Iteration 1 — Target: `prompt_defect` (applied_kept)
- **Failures Addressed:** EV-02, EV-06, EV-08, EV-10, EV-19, EV-21, EV-22
- **What Changed:** [prompt_defect] Refined the system prompt to ensure that the agent retrieves and includes required facts, invoking tools when necessary, and adhering to the Output Contract formatting.
- **Why:** Supporting chunks were retrieved, but the agent omitted required facts, failed to invoke an authorized tool, or violated Output Contract formatting (`Answer` and `Sources` sections).
- **Score Before -> After:** 0.764 -> 0.780 (Pass rate: 45.5% -> 54.5%)

## Iteration 2 — Target: `hallucination` (applied_kept)
- **Failures Addressed:** EV-01, EV-09, EV-13, EV-16
- **What Changed:** [hallucination] Refined extraction rules to prevent unverified numbers and citations, and lowered model temperature to reduce hallucinations.
- **Why:** Agent invented numbers, citations, or claims not present in retrieved chunks/tool outputs. Strengthen strict extraction rules, forbid unverified numbers, and lower temperature to 0.0.
- **Score Before -> After:** 0.780 -> 0.819 (Pass rate: 54.5% -> 59.1%)


## 6. What Still Fails and Why (Honest Post-Optimization Audit)
**9 of 22 cases still fail** in the final agent. Below is the exact case-by-case root-cause breakdown:

### `EV-01` (answerable) — Failure Category: `hallucination`
- **Question:** What is the minimum volume discount tier for orders?
- **Scores:** score=0.475, fact_coverage=0.50, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=[], fabricated_citations=['spares_catalogue.csv']).
- **Agent Answer Snippet:** ## Answer The minimum volume discount tier for orders with a subtotal of $5,000 USD or more in the spares_catalogue.csv file is a 5% volume discount. This information is derived from the nordic_marine_propulsion_terms.pdf document, which is referenced in the spares_catalogue.csv file.  ## Sources nordic_marine_propulsi

### `EV-02` (answerable) — Failure Category: `prompt_defect`
- **Question:** What is the unit price of the High-Pressure Fuel Pump Plunger?
- **Scores:** score=0.698, fact_coverage=0.45, grounded=True, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'spares_catalogue.csv', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Evidence was retrieved (ctx_cov=1.00), but answer achieved fact_coverage=0.45, contract_ok=True.
- **Agent Answer Snippet:** ## Answer The unit price of the High-Pressure Fuel Pump Plunger (part_id: SP-104) is $2150.0.  ## Sources spares_catalogue.csv

### `EV-06` (answerable) — Failure Category: `prompt_defect`
- **Question:** What is the payment term for the items purchased?
- **Scores:** score=0.450, fact_coverage=0.00, grounded=True, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Evidence was retrieved (ctx_cov=1.00), but answer achieved fact_coverage=0.00, contract_ok=True.
- **Agent Answer Snippet:** ## Answer The payment term for the items purchased is Net 45 calendar days from the Bill of Lading date. This information is derived from the document `nordic_marine_propulsion_terms.pdf` on Page 1, specifically in the Fees section.   ## Sources - `nordic_marine_propulsion_terms.pdf`

### `EV-09` (multi_doc) — Failure Category: `hallucination`
- **Question:** What is the total cost for ordering 3 Hydraulic Steering Gear Solenoid Valves (SP-203) and 2 Emergency Fire Pump Bronze Impellers (SP-204) considering the discount and handling fees, and what is the lead time for this order?
- **Scores:** score=0.650, fact_coverage=1.00, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'spares_catalogue.csv', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=['0.08', '2560', '2820', '430.4', '4949.6', '5099.6', '5184.6', '5380'], fabricated_citations=[]).
- **Agent Answer Snippet:** ## Answer  To calculate the total cost for ordering 3 Hydraulic Steering Gear Solenoid Valves (SP-203) and 2 Emergency Fire Pump Bronze Impellers (SP-204), we need to consider the unit prices, discounts, and handling fees. The lead time for this order is 9 days.  ### Step 1: Calculate the Unit Prices - **Hydraulic Stee

### `EV-10` (multi_doc) — Failure Category: `wrong_refusal`
- **Question:** What is the minimum order quantity and the vessel class for the Main Engine Fuel Injector Nozzle, and what is the cancellation fee if the order is canceled for this item?
- **Scores:** score=0.350, fact_coverage=0.00, grounded=True, refusal_correct=False
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Over-refusal: evidence was retrieved, yet the agent refused.
- **Agent Answer Snippet:** ## Answer The Main Engine Fuel Injector Nozzle is classified as a critical_spares item. According to the Nordic Marine Propulsion AS - Master Supply & Warranty Terms, the minimum order quantity for critical_spares items is not specified in the provided documents. However, the vessel class for this item is not mentioned

### `EV-13` (edge_case) — Failure Category: `hallucination`
- **Question:** How much would a customer save on the Main Engine Fuel Injector Nozzle (SP-101) if they ordered 15 units instead of 10 units, considering both volume discounts and quantity discounts?
- **Scores:** score=0.588, fact_coverage=0.89, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'spares_catalogue.csv', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=['1305', '13775', '13920', '14500', '1566', '18009', '19575', '21', '2175', '21750', '580', '725'], fabricated_citations=[]).
- **Agent Answer Snippet:** ## Answer To calculate the savings for the Main Engine Fuel Injector Nozzle (SP-101) when ordering 15 units instead of 10 units, we need to consider both volume discounts and quantity discounts.  1. **Volume Discount Calculation:**    - The volume discount tiers are:      - Orders with subtotal >= $5,000 USD receive a 

### `EV-15` (edge_case) — Failure Category: `hallucination`
- **Question:** What is the lead time for the Main Engine Fuel Injector Nozzle (SP-101) if the order is placed on a Friday, and the supplier is Nordic Marine Propulsion, considering the volume discount and express freight options?
- **Scores:** score=0.675, fact_coverage=0.86, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'spares_catalogue.csv', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=['145', '2755', '2900', '3085.6', '330.6'], fabricated_citations=[]).
- **Agent Answer Snippet:** ## Answer The lead time for the Main Engine Fuel Injector Nozzle (SP-101) from Nordic Marine Propulsion is 10 days. However, since the order is placed on a Friday, the lead time will be adjusted based on the volume discount and express freight options.  First, we need to determine if the order qualifies for a volume di

### `EV-19` (answerable) — Failure Category: `prompt_defect`
- **Question:** What is the unit price for the Cylinder Liner O-Ring Set (SP-103)?
- **Scores:** score=0.698, fact_coverage=0.45, grounded=True, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'spares_catalogue.csv', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Evidence was retrieved (ctx_cov=1.00), but answer achieved fact_coverage=0.45, contract_ok=True.
- **Agent Answer Snippet:** ## Answer The unit price for the Cylinder Liner O-Ring Set (SP-103) is $240.0.  ## Sources spares_catalogue.csv

### `EV-21` (answerable) — Failure Category: `prompt_defect`
- **Question:** What is the unit price for the Hydraulic Steering Gear Solenoid Valve (SP-203)?
- **Scores:** score=0.698, fact_coverage=0.45, grounded=True, refusal_correct=True
- **Retrieved Sources:** ['nordic_marine_propulsion_terms.pdf', 'spares_catalogue.csv', 'triton_auxiliary_systems_spec.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Evidence was retrieved (ctx_cov=1.00), but answer achieved fact_coverage=0.45, contract_ok=True.
- **Agent Answer Snippet:** ## Answer The unit price for the Hydraulic Steering Gear Solenoid Valve (SP-203) is $940.0.  ## Sources spares_catalogue.csv

## 7. Judge Hardening & Verification Safeguards
- **Verbosity Bias Defense:** Atomic per-fact checklist scoring + markdown fluff stripping + word-budget penalty when fact coverage is low.
- **Position Bias Defense:** Deterministic per-case shuffling of retrieved context blocks during grounding audit; dual-pass `(A,B)` + `(B,A)` swapping in pairwise prompt tournament.
- **Self-Preference Defense:** Deterministic hard vetoes (fabricated citation checker, novel unbacked numbers detector, regex+contract refusal detector) paired with isolated `judge_model` configuration.
