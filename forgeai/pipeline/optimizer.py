"""Stage 6: Critic-Optimizer Loop (max 3 targeted iterations + rollback + budget enforcement)."""

from __future__ import annotations

import copy
from collections import Counter
from typing import Callable, Optional

from forgeai.config import FactoryBudgetConfig
from forgeai.llm.client import BudgetExceededError, LLMClient
from forgeai.pipeline.judge import evaluate_single_case
from forgeai.prompts.optimizer import CRITIC_PATCH_SYSTEM, CRITIC_PATCH_USER
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import (
    AgentDefinition,
    EvalCase,
    IterationScorecard,
    JudgeVerdict,
    OptimizationChange,
)


def compute_scorecard(
    iteration: int,
    label: str,
    verdicts: list[JudgeVerdict],
) -> IterationScorecard:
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


def evaluate_agent(
    runner: AgentRunner,
    eval_cases: list[EvalCase],
    llm: LLMClient,
    use_llm_judge: bool = True,
) -> list[JudgeVerdict]:
    verdicts: list[JudgeVerdict] = []
    for case in eval_cases:
        resp = runner.run_turn(case.question)
        verdict = evaluate_single_case(
            llm=llm,
            case=case,
            response=resp,
            agent_def=runner.agent_def,
            use_llm_judge=use_llm_judge,
        )
        verdicts.append(verdict)
    return verdicts


def _apply_retrieval_fix(
    agent_def: AgentDefinition,
    failures: list[JudgeVerdict],
    iteration: int,
) -> tuple[AgentDefinition, str, dict, str]:
    updated = copy.deepcopy(agent_def)
    cfg = updated.retrieval_config
    before_cfg = cfg.model_dump()

    # Inspect whether misses are multi-doc / low-recall vs score-threshold filtered
    if iteration == 1 or cfg.top_k < 7:
        cfg.top_k = min(9, cfg.top_k + 2)
    cfg.score_threshold = round(max(0.02, cfg.score_threshold - 0.02), 3)
    cfg.query_expansion = True

    if any(f.category == "multi_doc" for f in failures):
        cfg.top_k = min(10, max(cfg.top_k, 7))
        cfg.chunk_overlap = min(200, cfg.chunk_overlap + 40)

    # If CSV/code misses occurred, shift weight toward BM25 lexical matching
    if any("csv" in " ".join(f.retrieved_sources).lower() or any(ch.isdigit() for ch in f.question) for f in failures):
        cfg.hybrid_alpha = round(max(0.25, cfg.hybrid_alpha - 0.12), 2)

    after_cfg = cfg.model_dump()
    diff = {
        k: {"before": before_cfg[k], "after": after_cfg[k]}
        for k in after_cfg
        if before_cfg[k] != after_cfg[k]
    }
    what_changed = f"Tuned retrieval_config: {diff}"
    why = (
        f"Diagnosed {len(failures)} retrieval_miss case(s) where expected source chunks/facts were absent from top-{before_cfg['top_k']} results."
    )
    return updated, what_changed, diff, why


def _apply_targeted_prompt_fix(
    llm: LLMClient,
    agent_def: AgentDefinition,
    category: str,
    failures: list[JudgeVerdict],
) -> tuple[AgentDefinition, str, dict, str]:
    updated = copy.deepcopy(agent_def)
    before_temp = updated.temperature
    before_thresh = updated.retrieval_config.score_threshold
    before_prompt = updated.system_prompt
    diff: dict = {}

    if category == "hallucination":
        updated.temperature = 0.0
        updated.retrieval_config.score_threshold = round(min(0.14, updated.retrieval_config.score_threshold + 0.02), 3)
        diagnosis = (
            "Agent invented numbers, citations, or claims not present in retrieved chunks/tool outputs. "
            "Strengthen strict extraction rules, forbid unverified numbers, and lower temperature to 0.0."
        )
    elif category == "wrong_refusal":
        under_refusals = [f for f in failures if not f.deterministic_checks.get("refusal_detected", False)]
        over_refusals = [f for f in failures if f.deterministic_checks.get("refusal_detected", False)]
        if len(under_refusals) >= len(over_refusals):
            diagnosis = (
                "Under-refusal: agent attempted to answer out-of-scope questions instead of refusing. "
                "Add explicit refusal triggers for out-of-scope topics while keeping in-scope behavior intact."
            )
        else:
            updated.retrieval_config.score_threshold = round(max(0.02, updated.retrieval_config.score_threshold - 0.02), 3)
            diagnosis = (
                "Over-refusal: agent refused valid questions even though supporting excerpts were retrieved. "
                "Clarify that when supporting evidence exists in Retrieved Document Excerpts, the agent MUST answer rather than refuse."
            )
    else:  # prompt_defect
        diagnosis = (
            "Supporting chunks were retrieved, but the agent omitted required facts, failed to invoke an authorized tool, "
            "or violated Output Contract formatting (`Answer` and `Sources` sections)."
        )

    failing_block = "\n".join(
        f"- [{f.case_id} | {f.category}] Q: {f.question}\n  Diagnosis: {f.explanation}"
        for f in failures[:5]
    )

    try:
        parsed, _ = llm.chat_json(
            [
                {"role": "system", "content": CRITIC_PATCH_SYSTEM},
                {
                    "role": "user",
                    "content": CRITIC_PATCH_USER.format(
                        failure_category=category,
                        diagnosis=diagnosis,
                        failing_cases_block=failing_block,
                        authorized_tools=updated.tools,
                        current_prompt=before_prompt,
                    ),
                },
            ],
            temperature=0.05,
            max_tokens=1200,
        )
        new_prompt = str(parsed.get("updated_system_prompt", "")).strip()
        patch_summary = str(parsed.get("patch_summary", "")).strip() or diagnosis
        if len(new_prompt) >= 60:
            updated.system_prompt = new_prompt
    except Exception as exc:
        patch_summary = f"Deterministic patch applied ({exc}): {diagnosis}"
        if category == "hallucination":
            updated.system_prompt += (
                "\n\nANTI-HALLUCINATION GUARD: Every number, SKU, date, and policy threshold MUST appear verbatim in Retrieved Document Excerpts or TOOL_RESULT. If missing, refuse."
            )
        elif category == "wrong_refusal":
            updated.system_prompt += (
                "\n\nREFUSAL CALIBRATION: Answer directly whenever facts exist in Retrieved Document Excerpts; refuse immediately ONLY when the topic is absent or out-of-scope."
            )
        else:
            updated.system_prompt += (
                "\n\nSYNTHESIS & CONTRACT RULE: Check ALL retrieved chunks (and call authorized tools for CSV/math) before answering, include every relevant rule, and end with `## Sources` listing exact filenames."
            )

    if updated.system_prompt != before_prompt:
        diff["system_prompt"] = {"summary": patch_summary, "chars_before": len(before_prompt), "chars_after": len(updated.system_prompt)}
    if updated.temperature != before_temp:
        diff["temperature"] = {"before": before_temp, "after": updated.temperature}
    if updated.retrieval_config.score_threshold != before_thresh:
        diff["score_threshold"] = {"before": before_thresh, "after": updated.retrieval_config.score_threshold}

    return updated, f"[{category}] {patch_summary}", diff, diagnosis


def run_critic_optimizer(
    llm: LLMClient,
    initial_agent: AgentDefinition,
    eval_cases: list[EvalCase],
    budget_cfg: FactoryBudgetConfig,
    use_llm_judge: bool = True,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> tuple[AgentDefinition, list[IterationScorecard], list[OptimizationChange], list[JudgeVerdict]]:
    """Run initial eval + up to 3 targeted Critic-Optimizer iterations with rollback and budget stop."""
    current_agent = copy.deepcopy(initial_agent)
    runner = AgentRunner(agent_def=current_agent, llm=llm, docs_dir=current_agent.docs_dir)

    if progress_cb:
        progress_cb("Running initial evaluation (Iteration 0)...")
    current_verdicts: list[JudgeVerdict] = []
    try:
        for case in eval_cases:
            resp = runner.run_turn(case.question)
            current_verdicts.append(
                evaluate_single_case(
                    llm=llm,
                    case=case,
                    response=resp,
                    agent_def=runner.agent_def,
                    use_llm_judge=use_llm_judge,
                )
            )
    except BudgetExceededError as exc:
        if not current_verdicts:
            raise
        llm.budget.stopped_reason = f"Initial evaluation partial stop due to budget: {exc}"
        scorecards = [compute_scorecard(0, "initial_baseline_partial", current_verdicts)]
        return current_agent, scorecards, [], current_verdicts

    scorecards: list[IterationScorecard] = [compute_scorecard(0, "initial_baseline", current_verdicts)]
    changes: list[OptimizationChange] = []

    flat_streak = 0
    attempted_categories: set[str] = set()

    for it in range(1, budget_cfg.max_iterations + 1):
        sc_prev = scorecards[-1]
        failures = [v for v in current_verdicts if not v.passed]
        if not failures or sc_prev.overall_pass_rate >= budget_cfg.target_pass_rate:
            break

        # Budget enforcement stretch check
        if llm.remaining_budget_fraction() < 0.12:
            llm.budget.stopped_reason = "Early stop: remaining token/time budget < 12%."
            break

        # Choose targeted failure category (retrieval_miss prioritized if >=2 misses or unaddressed)
        counts = Counter(v.failure_category for v in failures if v.failure_category)
        if not counts:
            break

        if counts.get("retrieval_miss", 0) >= 2 and "retrieval_miss" not in attempted_categories:
            target_cat = "retrieval_miss"
        else:
            # Pick highest-frequency category not yet tried, or highest overall
            ranked = [c for c, _ in counts.most_common()]
            target_cat = next((c for c in ranked if c not in attempted_categories), ranked[0])
        attempted_categories.add(target_cat)

        cat_failures = [v for v in failures if v.failure_category == target_cat]
        if progress_cb:
            progress_cb(f"Iteration {it}: targeting {len(cat_failures)} '{target_cat}' failure(s)...")

        if target_cat == "retrieval_miss":
            candidate_agent, what_changed, diff, why = _apply_retrieval_fix(current_agent, cat_failures, it)
        else:
            candidate_agent, what_changed, diff, why = _apply_targeted_prompt_fix(
                llm, current_agent, target_cat, cat_failures
            )

        candidate_agent.version = f"0.{it}.0"
        candidate_runner = AgentRunner(
            agent_def=candidate_agent,
            llm=llm,
            docs_dir=candidate_agent.docs_dir,
            loaded_docs=runner.loaded_docs,
            inventory=runner.inventory,
        )

        try:
            new_verdicts = evaluate_agent(candidate_runner, eval_cases, llm, use_llm_judge=use_llm_judge)
        except BudgetExceededError as exc:
            changes.append(
                OptimizationChange(
                    iteration=it,
                    target_category=target_cat,
                    failures_addressed=[f.case_id for f in cat_failures],
                    what_changed=what_changed,
                    config_diff=diff,
                    why=f"{why} | Budget exceeded mid-eval: {exc}",
                    score_before=sc_prev.mean_score,
                    score_after=sc_prev.mean_score,
                    pass_rate_before=sc_prev.overall_pass_rate,
                    pass_rate_after=sc_prev.overall_pass_rate,
                    status="stopped_early",
                )
            )
            break

        sc_new = compute_scorecard(it, f"iter_{it}_{target_cat}", new_verdicts)
        gain = sc_new.mean_score - sc_prev.mean_score
        pass_gain = sc_new.overall_pass_rate - sc_prev.overall_pass_rate

        # Rollback guard: never keep a patch that degrades performance
        if sc_new.mean_score < sc_prev.mean_score - 0.005 and sc_new.overall_pass_rate <= sc_prev.overall_pass_rate:
            status = "rolled_back"
            scorecards.append(sc_new)
            changes.append(
                OptimizationChange(
                    iteration=it,
                    target_category=target_cat,
                    failures_addressed=[f.case_id for f in cat_failures],
                    what_changed=what_changed,
                    config_diff=diff,
                    why=why + " (Rolled back because score regressed.)",
                    score_before=sc_prev.mean_score,
                    score_after=sc_new.mean_score,
                    pass_rate_before=sc_prev.overall_pass_rate,
                    pass_rate_after=sc_new.overall_pass_rate,
                    status=status,
                )
            )
            flat_streak += 1
        else:
            status = "applied_kept"
            current_agent = candidate_agent
            runner = candidate_runner
            current_verdicts = new_verdicts
            scorecards.append(sc_new)
            changes.append(
                OptimizationChange(
                    iteration=it,
                    target_category=target_cat,
                    failures_addressed=[f.case_id for f in cat_failures],
                    what_changed=what_changed,
                    config_diff=diff,
                    why=why,
                    score_before=sc_prev.mean_score,
                    score_after=sc_new.mean_score,
                    pass_rate_before=sc_prev.overall_pass_rate,
                    pass_rate_after=sc_new.overall_pass_rate,
                    status=status,
                )
            )
            if gain < budget_cfg.min_gain_threshold and pass_gain <= 0.0:
                flat_streak += 1
            else:
                flat_streak = 0

        if flat_streak >= 2:
            llm.budget.stopped_reason = (
                f"Early stop at iteration {it}: consecutive marginal gain below {budget_cfg.min_gain_threshold:.1%}."
            )
            break

    return current_agent, scorecards, changes, current_verdicts
