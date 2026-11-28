"""Stage 7: Honest Reporting — scorecards, iteration logs, and transparent failure diagnostics."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from forgeai.schemas.models import (
    AgentDefinition,
    BudgetState,
    EvalCase,
    IterationScorecard,
    JudgeVerdict,
    OptimizationChange,
    RequirementsDoc,
    TournamentCandidateResult,
)


def compute_scorecard(
    iteration: int,
    label: str,
    verdicts: list[JudgeVerdict],
) -> IterationScorecard:
    """Aggregate case-level JudgeVerdict records into an IterationScorecard."""
    total = len(verdicts)
    if total == 0:
        return IterationScorecard(
            iteration=iteration,
            label=label,
            total_cases=0,
            passed_cases=0,
            overall_pass_rate=0.0,
            mean_score=0.0,
            grounding_rate=0.0,
            refusal_accuracy=0.0,
            contract_compliance_rate=0.0,
        )

    passed = sum(1 for v in verdicts if v.passed)
    cat_groups: dict[str, list[JudgeVerdict]] = {}
    for v in verdicts:
        cat_groups.setdefault(v.category, []).append(v)

    cat_pass_rates = {
        cat: round(sum(1 for x in items if x.passed) / len(items), 3)
        for cat, items in cat_groups.items()
    }
    fail_counts = dict(
        Counter(v.failure_category for v in verdicts if not v.passed and v.failure_category)
    )

    return IterationScorecard(
        iteration=iteration,
        label=label,
        total_cases=total,
        passed_cases=passed,
        overall_pass_rate=round(passed / total, 4),
        mean_score=round(sum(v.score for v in verdicts) / total, 4),
        grounding_rate=round(sum(1 for v in verdicts if v.grounded) / total, 4),
        refusal_accuracy=round(sum(1 for v in verdicts if v.refusal_correct) / total, 4),
        contract_compliance_rate=round(sum(1 for v in verdicts if v.contract_compliant) / total, 4),
        category_pass_rates=cat_pass_rates,
        failure_counts=fail_counts,
        mean_latency_s=round(sum(v.latency_seconds for v in verdicts) / total, 3),
        tokens_used=sum(v.tokens_used for v in verdicts),
    )


def render_requirements_md(req: RequirementsDoc) -> str:
    lines = [
        "# ForgeAI Requirements Document",
        "",
        f"- **Brief:** {req.brief}",
        f"- **Scope:** {req.scope}",
        f"- **Audience:** {req.audience}",
        f"- **Tone:** {req.tone}",
        f"- **Human Checkpoint:** `{req.human_checkpoint_status}`",
        "",
        "## Must-Answer Topics",
        *[f"- {t}" for t in req.must_answer_topics],
        "",
        "## Must-Refuse Topics",
        *[f"- {t}" for t in req.must_refuse_topics],
        "",
        "## Clarifying Q&A (<= 5)",
    ]
    for idx, qa in enumerate(req.clarifying_qa, 1):
        lines.append(f"{idx}. **{qa.question}**  \n   Answer (`{qa.source}`): {qa.answer}")

    lines.extend(
        [
            "",
            "## Groundability Guard Audit",
            f"- **Status:** `{req.groundability.status}` (Proceed Allowed: `{req.groundability.proceed_allowed}`, Supported Ratio: `{req.groundability.supported_ratio:.0%}`)",
            f"- **Summary:** {req.groundability.summary}",
        ]
    )
    if req.groundability.assessments:
        lines.append("")
        lines.append("| Capability | Status | Severity | Evidence |")
        lines.append("|---|---|---|---|")
        for a in req.groundability.assessments:
            lines.append(f"| {a.requested_capability} | `{a.status}` | {a.severity} | {a.evidence} |")

    if req.assumptions:
        lines.extend(["", "## Explicit Assumptions", *[f"- {a}" for a in req.assumptions]])

    return "\n".join(lines) + "\n"


def render_scorecard_md(scorecards: list[IterationScorecard]) -> str:
    lines = [
        "# Per-Iteration Quality Scorecard",
        "",
        "| Iteration | Label | Pass Rate | Mean Score | Grounding | Refusal Acc | Contract Ok | Failures (R / P / H / W) | Tokens | Mean Latency |",
        "|---|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for sc in scorecards:
        fc = sc.failure_counts
        f_str = (
            f"{fc.get('retrieval_miss', 0)} / "
            f"{fc.get('prompt_defect', 0)} / "
            f"{fc.get('hallucination', 0)} / "
            f"{fc.get('wrong_refusal', 0)}"
        )
        lines.append(
            f"| {sc.iteration} | `{sc.label}` | {sc.overall_pass_rate:.1%} ({sc.passed_cases}/{sc.total_cases}) | "
            f"{sc.mean_score:.3f} | {sc.grounding_rate:.1%} | {sc.refusal_accuracy:.1%} | "
            f"{sc.contract_compliance_rate:.1%} | {f_str} | {sc.tokens_used:,} | {sc.mean_latency_s:.2f}s |"
        )
    lines.append("")
    lines.append("_Failure legend: R = retrieval_miss, P = prompt_defect, H = hallucination, W = wrong_refusal._")
    return "\n".join(lines) + "\n"


def render_iteration_log_md(changes: list[OptimizationChange]) -> str:
    lines = ["# Critic-Optimizer Iteration Log", ""]
    if not changes:
        lines.append("No optimization patches were needed or budget stopped before iteration 1.")
        return "\n".join(lines) + "\n"

    for ch in changes:
        lines.extend(
            [
                f"## Iteration {ch.iteration} — Target: `{ch.target_category}` ({ch.status})",
                f"- **Failures Addressed:** {', '.join(ch.failures_addressed) or 'none'}",
                f"- **What Changed:** {ch.what_changed}",
                f"- **Why:** {ch.why}",
                f"- **Score Before -> After:** {ch.score_before:.3f} -> {ch.score_after:.3f} "
                f"(Pass rate: {ch.pass_rate_before:.1%} -> {ch.pass_rate_after:.1%})",
                "",
            ]
        )
    return "\n".join(lines) + "\n"


def render_final_report_md(
    requirements: RequirementsDoc,
    agent_def: AgentDefinition,
    eval_cases: list[EvalCase],
    scorecards: list[IterationScorecard],
    changes: list[OptimizationChange],
    final_verdicts: list[JudgeVerdict],
    budget: BudgetState,
    tournament_results: list[TournamentCandidateResult] | None = None,
) -> str:
    active_sc = compute_scorecard(
        scorecards[-1].iteration if scorecards else 0,
        "final_delivered_agent",
        final_verdicts,
    )

    lines = [
        f"# ForgeAI Honest Quality Report — {agent_def.name}",
        "",
        "## 1. Executive Summary",
        f"- **Brief:** {requirements.brief}",
        f"- **Delivered Agent ID / Version:** `{agent_def.agent_id}` (`v{agent_def.version}`, prompt strategy: `{agent_def.prompt_strategy_name}`)",
        f"- **Final Pass Rate:** **{active_sc.overall_pass_rate:.1%}** ({active_sc.passed_cases}/{active_sc.total_cases} cases passed)",
        f"- **Mean Composite Score:** **{active_sc.mean_score:.3f}**",
        f"- **Grounding Rate:** {active_sc.grounding_rate:.1%} | **Refusal Accuracy:** {active_sc.refusal_accuracy:.1%} | **Contract Compliance:** {active_sc.contract_compliance_rate:.1%}",
        f"- **Budget Usage:** {budget.tokens_used:,}/{budget.max_tokens:,} tokens | {budget.elapsed_seconds:.1f}s/{budget.max_seconds:.0f}s | {budget.llm_calls} LLM calls",
    ]
    if budget.stopped_reason:
        lines.append(f"- **Budget / Stop Note:** {budget.stopped_reason}")

    lines.extend(["", "## 2. Tool Registry Selection Audit", "| Tool | Attached | Rationale & Evidence |", "|---|---|---|"])
    for ta in agent_def.tool_audit:
        lines.append(f"| `{ta.tool_name}` | `{ta.attached}` | {ta.reason} ({ta.evidence_from_brief_or_docs}) |")

    if tournament_results:
        lines.extend(
            [
                "",
                "## 3. Prompt Tournament Comparison (Position-Swapped Pairwise + Eval Subset)",
                "| Strategy | Pass Rate | Mean Score | Pairwise Wins | Ties | Position Consistency |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for tr in tournament_results:
            lines.append(
                f"| `{tr.strategy_name}` | {tr.pass_rate:.1%} | {tr.mean_score:.3f} | "
                f"{tr.pairwise_wins} | {tr.pairwise_ties} | {tr.position_consistent_rate:.1%} |"
            )

    lines.extend(["", "## 4. Per-Iteration Scorecard", render_scorecard_md(scorecards)])
    lines.extend(["## 5. Critic-Optimizer Change History", render_iteration_log_md(changes)])

    # Honest failure diagnosis (Requirement 7)
    failing = [v for v in final_verdicts if not v.passed]
    lines.extend(["## 6. What Still Fails and Why (Honest Post-Optimization Audit)"])
    if not failing:
        lines.append(
            "All generated eval cases passed on this run, though real-world unseen phrasing or document updates "
            "may still expose retrieval boundary limits under a small quantized open model."
        )
    else:
        lines.append(
            f"**{len(failing)} of {len(final_verdicts)} cases still fail** in the final agent. "
            "Below is the exact case-by-case root-cause breakdown:"
        )
        lines.append("")
        for v in failing:
            lines.extend(
                [
                    f"### `{v.case_id}` ({v.category}) — Failure Category: `{v.failure_category}`",
                    f"- **Question:** {v.question}",
                    f"- **Scores:** score={v.score:.3f}, fact_coverage={v.fact_coverage:.2f}, grounded={v.grounded}, refusal_correct={v.refusal_correct}",
                    f"- **Retrieved Sources:** {v.retrieved_sources or ['none']} | **Tools Used:** {v.tools_used or ['none']}",
                    f"- **Why it failed:** {v.explanation}",
                    f"- **Agent Answer Snippet:** {v.agent_answer[:320].replace(chr(10), ' ')}",
                    "",
                ]
            )

    lines.extend(
        [
            "## 7. Judge Hardening & Verification Safeguards",
            "- **Verbosity Bias Defense:** Atomic per-fact checklist scoring + markdown fluff stripping + word-budget penalty when fact coverage is low.",
            "- **Position Bias Defense:** Deterministic per-case shuffling of retrieved context blocks during grounding audit; dual-pass `(A,B)` + `(B,A)` swapping in pairwise prompt tournament.",
            "- **Self-Preference Defense:** Deterministic hard vetoes (fabricated citation checker, novel unbacked numbers detector, regex+contract refusal detector) paired with isolated `judge_model` configuration.",
            "",
        ]
    )
    return "\n".join(lines)


def save_run_artifacts(
    output_dir: str | Path,
    requirements: RequirementsDoc,
    agent_def: AgentDefinition,
    eval_cases: list[EvalCase],
    scorecards: list[IterationScorecard],
    changes: list[OptimizationChange],
    final_verdicts: list[JudgeVerdict],
    budget: BudgetState,
    tournament_results: list[TournamentCandidateResult] | None = None,
) -> Path:
    """Persist every artifact required for grading and auditability."""
    out = Path(output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    (out / "requirements.json").write_text(requirements.model_dump_json(indent=2), encoding="utf-8")
    (out / "requirements.md").write_text(render_requirements_md(requirements), encoding="utf-8")
    (out / "agent_definition.json").write_text(agent_def.model_dump_json(indent=2), encoding="utf-8")
    (out / "eval_set.json").write_text(
        json.dumps([c.model_dump() for c in eval_cases], indent=2), encoding="utf-8"
    )
    (out / "scorecard.json").write_text(
        json.dumps([s.model_dump() for s in scorecards], indent=2), encoding="utf-8"
    )
    (out / "scorecard.md").write_text(render_scorecard_md(scorecards), encoding="utf-8")
    (out / "iteration_log.json").write_text(
        json.dumps([c.model_dump() for c in changes], indent=2), encoding="utf-8"
    )
    (out / "iteration_log.md").write_text(render_iteration_log_md(changes), encoding="utf-8")
    (out / "final_verdicts.json").write_text(
        json.dumps([v.model_dump() for v in final_verdicts], indent=2), encoding="utf-8"
    )
    (out / "budget.json").write_text(budget.model_dump_json(indent=2), encoding="utf-8")
    if tournament_results:
        (out / "tournament_results.json").write_text(
            json.dumps([t.model_dump() for t in tournament_results], indent=2), encoding="utf-8"
        )

    report_md = render_final_report_md(
        requirements=requirements,
        agent_def=agent_def,
        eval_cases=eval_cases,
        scorecards=scorecards,
        changes=changes,
        final_verdicts=final_verdicts,
        budget=budget,
        tournament_results=tournament_results,
    )
    (out / "final_report.md").write_text(report_md, encoding="utf-8")
    return out
