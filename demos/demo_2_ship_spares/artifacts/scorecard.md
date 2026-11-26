# Per-Iteration Quality Scorecard

| Iteration | Label | Pass Rate | Mean Score | Grounding | Refusal Acc | Contract Ok | Failures (R / P / H / W) | Tokens | Mean Latency |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| 0 | `initial_baseline` | 45.5% (10/22) | 0.764 | 81.8% | 95.5% | 90.9% | 0 / 7 / 4 / 1 | 63,787 | 7.21s |
| 1 | `iter_1_prompt_defect` | 54.5% (12/22) | 0.780 | 81.8% | 100.0% | 95.5% | 0 / 6 / 4 / 0 | 48,935 | 5.39s |
| 2 | `iter_2_hallucination` | 59.1% (13/22) | 0.819 | 81.8% | 95.5% | 90.9% | 0 / 4 / 4 / 1 | 52,246 | 5.82s |

_Failure legend: R = retrieval_miss, P = prompt_defect, H = hallucination, W = wrong_refusal._
