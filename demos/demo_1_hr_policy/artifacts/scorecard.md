# Per-Iteration Quality Scorecard

| Iteration | Label | Pass Rate | Mean Score | Grounding | Refusal Acc | Contract Ok | Failures (R / P / H / W) | Tokens | Mean Latency |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| 0 | `initial_baseline` | 77.3% (17/22) | 0.849 | 90.9% | 95.5% | 100.0% | 0 / 2 / 2 / 1 | 26,015 | 4.53s |
| 1 | `iter_1_prompt_defect` | 86.4% (19/22) | 0.865 | 90.9% | 95.5% | 100.0% | 0 / 0 / 2 / 1 | 26,151 | 4.59s |
| 2 | `iter_2_hallucination` | 77.3% (17/22) | 0.839 | 86.4% | 95.5% | 100.0% | 0 / 1 / 3 / 1 | 27,478 | 4.64s |
| 3 | `iter_3_wrong_refusal` | 81.8% (18/22) | 0.852 | 86.4% | 95.5% | 100.0% | 0 / 0 / 3 / 1 | 26,774 | 4.52s |

_Failure legend: R = retrieval_miss, P = prompt_defect, H = hallucination, W = wrong_refusal._
