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

