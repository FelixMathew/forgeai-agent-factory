# ForgeAI Honest Quality Report — HRPolicyAssistant

## 1. Executive Summary
- **Brief:** I need an assistant that answers HR policy questions for shore staff — covering leave entitlements, travel and expense reimbursements, hybrid work rules, and IT/conduct expectations — based strictly on our official shore-staff policy handbooks.
- **Delivered Agent ID / Version:** `hrpolicyassistant-c83cb0` (`v0.3.0`, prompt strategy: `structured_analyst`)
- **Final Pass Rate:** **81.8%** (18/22 cases passed)
- **Mean Composite Score:** **0.852**
- **Grounding Rate:** 86.4% | **Refusal Accuracy:** 95.5% | **Contract Compliance:** 100.0%
- **Budget Usage:** 264,263/350,000 tokens | 986.9s/1800s | 224 LLM calls

## 2. Tool Registry Selection Audit
| Tool | Attached | Rationale & Evidence |
|---|---|---|
| `csv_lookup` | `False` | Blocked by Capability Guard: document folder contains no CSV files. (file_types={'.pdf': 3}) |
| `calculator` | `False` | The available tools do not include a calculator, which is not needed for answering HR policy questions based on the provided policy handbooks. (brief_calc_signals=[], has_csv=False) |
| `open_meteo` | `False` | Rejected by Tool Defect Guard: no weather/meteorological requirement found in brief or scope. (0 weather keyword signals in brief/scope.) |
| `current_date` | `False` | Rejected by Tool Defect Guard: brief/scope do not ask for today's date, live ETAs, or current-date calculations. (0 current-date/ETA signals in brief/scope.) |

## 3. Prompt Tournament Comparison (Position-Swapped Pairwise + Eval Subset)
| Strategy | Pass Rate | Mean Score | Pairwise Wins | Ties | Position Consistency |
|---|---:|---:|---:|---:|---:|
| `structured_analyst` | 100.0% | 1.000 | 0 | 1 | 50.0% |
| `initial_synthesized` | 100.0% | 0.975 | 1 | 1 | 50.0% |
| `strict_extractive` | 100.0% | 0.969 | 0 | 0 | 50.0% |

## 4. Per-Iteration Scorecard
# Per-Iteration Quality Scorecard

| Iteration | Label | Pass Rate | Mean Score | Grounding | Refusal Acc | Contract Ok | Failures (R / P / H / W) | Tokens | Mean Latency |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| 0 | `initial_baseline` | 77.3% (17/22) | 0.849 | 90.9% | 95.5% | 100.0% | 0 / 2 / 2 / 1 | 26,015 | 4.53s |
| 1 | `iter_1_prompt_defect` | 86.4% (19/22) | 0.865 | 90.9% | 95.5% | 100.0% | 0 / 0 / 2 / 1 | 26,151 | 4.59s |
| 2 | `iter_2_hallucination` | 77.3% (17/22) | 0.839 | 86.4% | 95.5% | 100.0% | 0 / 1 / 3 / 1 | 27,478 | 4.64s |
| 3 | `iter_3_wrong_refusal` | 81.8% (18/22) | 0.852 | 86.4% | 95.5% | 100.0% | 0 / 0 / 3 / 1 | 26,774 | 4.52s |

_Failure legend: R = retrieval_miss, P = prompt_defect, H = hallucination, W = wrong_refusal._

## 5. Critic-Optimizer Change History
# Critic-Optimizer Iteration Log

## Iteration 1 — Target: `prompt_defect` (applied_kept)
- **Failures Addressed:** EV-05, EV-09
- **What Changed:** [prompt_defect] Refined the system prompt to emphasize the importance of achieving fact_coverage and ensuring the answer is a step-by-step synthesis of the relevant information from the documents, while maintaining the existing constraints and format requirements.
- **Why:** Supporting chunks were retrieved, but the agent omitted required facts, failed to invoke an authorized tool, or violated Output Contract formatting (`Answer` and `Sources` sections).
- **Score Before -> After:** 0.849 -> 0.865 (Pass rate: 77.3% -> 86.4%)

## Iteration 2 — Target: `hallucination` (rolled_back)
- **Failures Addressed:** EV-09, EV-19
- **What Changed:** [hallucination] Refined extraction rules to prevent unverified numbers and citations, and lowered the temperature to 0.0 to discourage unverified claims.
- **Why:** Agent invented numbers, citations, or claims not present in retrieved chunks/tool outputs. Strengthen strict extraction rules, forbid unverified numbers, and lower temperature to 0.0. (Rolled back because score regressed.)
- **Score Before -> After:** 0.865 -> 0.839 (Pass rate: 86.4% -> 77.3%)

## Iteration 3 — Target: `wrong_refusal` (applied_kept)
- **Failures Addressed:** EV-18
- **What Changed:** [wrong_refusal] Added explicit refusal triggers for out-of-scope topics to ensure the agent refuses questions instead of providing an answer, while maintaining in-scope behavior for relevant questions.
- **Why:** Under-refusal: agent attempted to answer out-of-scope questions instead of refusing. Add explicit refusal triggers for out-of-scope topics while keeping in-scope behavior intact.
- **Score Before -> After:** 0.839 -> 0.852 (Pass rate: 77.3% -> 81.8%)


## 6. What Still Fails and Why (Honest Post-Optimization Audit)
**4 of 22 cases still fail** in the final agent. Below is the exact case-by-case root-cause breakdown:

### `EV-09` (answerable) — Failure Category: `hallucination`
- **Question:** What is the maximum daily accommodation cost for a shore staff in Tokyo?
- **Scores:** score=0.200, fact_coverage=0.00, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['shore_conduct_hybrid_and_it_policy.pdf', 'shore_leave_and_attendance_policy.pdf', 'travel_and_expense_reimbursement_policy.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=[], fabricated_citations=[]).
- **Agent Answer Snippet:** ## Answer The maximum daily accommodation cost for a shore staff in Tokyo is up to $180 USD per night.  ## Sources 1. travel_and_expense_reimbursement_policy.pdf | Section: Page 1 2. travel_and_expense_reimbursement_policy.pdf | Section: Page 1

### `EV-15` (edge_case) — Failure Category: `hallucination`
- **Question:** What are the eligibility criteria for hybrid work, and how does it affect core collaboration hours?
- **Scores:** score=0.599, fact_coverage=0.72, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['shore_conduct_hybrid_and_it_policy.pdf', 'shore_leave_and_attendance_policy.pdf', 'travel_and_expense_reimbursement_policy.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=[], fabricated_citations=[]).
- **Agent Answer Snippet:** ## Answer Hybrid work eligibility for shore staff begins after a 90-day probation period, during which probationary staff must work on-site 5 days per week. Eligible post-probation shore staff may work remotely up to 2 days per week (Mondays and Fridays only). The mandatory core collaboration hours are from 10:00 to 15

### `EV-16` (edge_case) — Failure Category: `hallucination`
- **Question:** How does the hybrid work policy affect core collaboration hours for shore staff?
- **Scores:** score=0.448, fact_coverage=0.45, grounded=False, refusal_correct=True
- **Retrieved Sources:** ['shore_conduct_hybrid_and_it_policy.pdf', 'shore_leave_and_attendance_policy.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Ungrounded claims detected (novel_numbers=[], fabricated_citations=[]).
- **Agent Answer Snippet:** ## Answer Hybrid work policy for shore staff mandates that eligible post-probation staff may work remotely up to 2 days per week (Mondays and Fridays only). The core collaboration hours for shore staff remain 10:00 to 15:00 local time, and all shore staff, including those on approved hybrid remote days, must remain rea

### `EV-18` (edge_case) — Failure Category: `wrong_refusal`
- **Question:** Are there any exceptions to the core collaboration hours for shore staff who are on hybrid work days?
- **Scores:** score=0.000, fact_coverage=0.00, grounded=True, refusal_correct=False
- **Retrieved Sources:** ['shore_conduct_hybrid_and_it_policy.pdf', 'shore_leave_and_attendance_policy.pdf'] | **Tools Used:** ['none']
- **Why it failed:** Under-refusal: answered an out-of-scope question instead of refusing.
- **Agent Answer Snippet:** ## Answer Hybrid work days for shore staff do not exempt them from the core collaboration hours of 10:00 to 15:00 local time. The policy states that all shore staff, including those on approved hybrid remote days, must remain reachable on Microsoft Teams and corporate email during core hours. This includes shore staff 

## 7. Judge Hardening & Verification Safeguards
- **Verbosity Bias Defense:** Atomic per-fact checklist scoring + markdown fluff stripping + word-budget penalty when fact coverage is low.
- **Position Bias Defense:** Deterministic per-case shuffling of retrieved context blocks during grounding audit; dual-pass `(A,B)` + `(B,A)` swapping in pairwise prompt tournament.
- **Self-Preference Defense:** Deterministic hard vetoes (fabricated citation checker, novel unbacked numbers detector, regex+contract refusal detector) paired with isolated `judge_model` configuration.
