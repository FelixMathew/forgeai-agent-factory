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

