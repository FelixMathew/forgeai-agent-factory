"""Stretch Goal: Factory vs Hand-Written Human Baseline comparison."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from forgeai.llm.client import LLMClient
from forgeai.pipeline.judge import evaluate_single_case, pairwise_compare_position_swapped
from forgeai.pipeline.optimizer import compute_scorecard
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import AgentDefinition, EvalCase, JudgeVerdict


def compare_factory_vs_human(
    factory_artifacts_dir: str | Path,
    human_definition_path: str | Path,
    llm: LLMClient,
    docs_dir: Optional[str | Path] = None,
    use_llm_judge: bool = True,
) -> dict[str, Any]:
    """Evaluate both the ForgeAI-produced agent and a hand-written human baseline on identical eval cases."""
    art_dir = Path(factory_artifacts_dir).resolve()
    factory_agent = AgentDefinition.model_validate_json(
        (art_dir / "agent_definition.json").read_text(encoding="utf-8")
    )
    human_agent = AgentDefinition.model_validate_json(
        Path(human_definition_path).resolve().read_text(encoding="utf-8")
    )
    effective_docs = Path(docs_dir).resolve() if docs_dir else Path(factory_agent.docs_dir)
    if not effective_docs.exists():
        effective_docs = art_dir.parent / "docs"
    human_agent.docs_dir = str(effective_docs)

    eval_cases = [
        EvalCase.model_validate(x)
        for x in json.loads((art_dir / "eval_set.json").read_text(encoding="utf-8"))
    ]

    f_runner = AgentRunner(factory_agent, llm=llm, docs_dir=effective_docs)
    h_runner = AgentRunner(
        human_agent,
        llm=llm,
        docs_dir=effective_docs,
        loaded_docs=f_runner.loaded_docs,
        inventory=f_runner.inventory,
    )

    f_verdicts: list[JudgeVerdict] = []
    h_verdicts: list[JudgeVerdict] = []
    factory_wins: list[dict[str, Any]] = []
    human_wins: list[dict[str, Any]] = []
    ties: int = 0

    for case in eval_cases:
        f_resp = f_runner.run_turn(case.question)
        h_resp = h_runner.run_turn(case.question)

        fv = evaluate_single_case(llm, case, f_resp, factory_agent, use_llm_judge=use_llm_judge)
        hv = evaluate_single_case(llm, case, h_resp, human_agent, use_llm_judge=use_llm_judge)
        f_verdicts.append(fv)
        h_verdicts.append(hv)

        pw_winner = "TIE"
        if use_llm_judge:
            pw = pairwise_compare_position_swapped(llm, case, f_resp.answer, h_resp.answer)
            pw_winner = pw["winner"]

        if (fv.passed and not hv.passed) or (fv.score - hv.score >= 0.08) or pw_winner == "A":
            factory_wins.append(
                {
                    "case_id": case.case_id,
                    "category": case.category,
                    "question": case.question,
                    "factory_score": fv.score,
                    "human_score": hv.score,
                    "why": (
                        f"Factory passed={fv.passed} ({fv.failure_category or 'ok'}) "
                        f"vs Human passed={hv.passed} ({hv.failure_category or 'ok'}), pairwise={pw_winner}"
                    ),
                }
            )
        elif (hv.passed and not fv.passed) or (hv.score - fv.score >= 0.08) or pw_winner == "B":
            human_wins.append(
                {
                    "case_id": case.case_id,
                    "category": case.category,
                    "question": case.question,
                    "factory_score": fv.score,
                    "human_score": hv.score,
                    "why": (
                        f"Human passed={hv.passed} ({hv.failure_category or 'ok'}) "
                        f"vs Factory passed={fv.passed} ({fv.failure_category or 'ok'}), pairwise={pw_winner}"
                    ),
                }
            )
        else:
            ties += 1

    f_sc = compute_scorecard(0, "forgeai_factory", f_verdicts)
    h_sc = compute_scorecard(0, "human_baseline", h_verdicts)

    result = {
        "factory_scorecard": f_sc.model_dump(),
        "human_scorecard": h_sc.model_dump(),
        "factory_wins": factory_wins,
        "human_wins": human_wins,
        "ties": ties,
    }
    (art_dir / "baseline_comparison.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (art_dir / "baseline_comparison.md").write_text(_render_baseline_md(result), encoding="utf-8")
    return result


def _render_baseline_md(res: dict[str, Any]) -> str:
    fs = res["factory_scorecard"]
    hs = res["human_scorecard"]
    lines = [
        "# Factory vs Hand-Written Human Baseline Comparison",
        "",
        "| Metric | ForgeAI Factory | Human Baseline | Delta (Factory - Human) |",
        "|---|---:|---:|---:|",
        f"| Overall Pass Rate | {fs['overall_pass_rate']:.1%} | {hs['overall_pass_rate']:.1%} | {fs['overall_pass_rate'] - hs['overall_pass_rate']:+.1%} |",
        f"| Mean Score | {fs['mean_score']:.3f} | {hs['mean_score']:.3f} | {fs['mean_score'] - hs['mean_score']:+.3f} |",
        f"| Grounding Rate | {fs['grounding_rate']:.1%} | {hs['grounding_rate']:.1%} | {fs['grounding_rate'] - hs['grounding_rate']:+.1%} |",
        f"| Refusal Accuracy | {fs['refusal_accuracy']:.1%} | {hs['refusal_accuracy']:.1%} | {fs['refusal_accuracy'] - hs['refusal_accuracy']:+.1%} |",
        f"| Contract Compliance | {fs['contract_compliance_rate']:.1%} | {hs['contract_compliance_rate']:.1%} | {fs['contract_compliance_rate'] - hs['contract_compliance_rate']:+.1%} |",
        f"| Mean Latency | {fs['mean_latency_s']:.2f}s | {hs['mean_latency_s']:.2f}s | {fs['mean_latency_s'] - hs['mean_latency_s']:+.2f}s |",
        "",
        f"**Head-to-Head:** Factory Wins = {len(res['factory_wins'])} | Human Wins = {len(res['human_wins'])} | Ties = {res['ties']}",
        "",
        "## Where ForgeAI Beats the Human Baseline",
    ]
    if not res["factory_wins"]:
        lines.append("- No clear case-level factory advantage on this run.")
    for item in res["factory_wins"]:
        lines.append(
            f"- **`{item['case_id']}` ({item['category']})**: {item['question']} "
            f"(Factory={item['factory_score']:.2f}, Human={item['human_score']:.2f}) — {item['why']}"
        )

    lines.extend(["", "## Where ForgeAI Loses to the Human Baseline"])
    if not res["human_wins"]:
        lines.append("- No clear case-level human advantage on this run.")
    for item in res["human_wins"]:
        lines.append(
            f"- **`{item['case_id']}` ({item['category']})**: {item['question']} "
            f"(Human={item['human_score']:.2f}, Factory={item['factory_score']:.2f}) — {item['why']}"
        )

    return "\n".join(lines) + "\n"
