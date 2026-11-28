"""End-to-end ForgeAI Factory Orchestrator connecting all 9 core stages + stretch goals."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from forgeai.config import FactoryBudgetConfig, LLMConfig
from forgeai.ingestion.loader import LoadedDocument, inspect_and_load_corpus
from forgeai.llm.client import BudgetExceededError, LLMClient
from forgeai.pipeline.eval_generator import generate_eval_set
from forgeai.pipeline.generator import generate_agent_definition, generate_prompt_candidates
from forgeai.pipeline.intake import run_intake
from forgeai.pipeline.judge import evaluate_single_case, pairwise_compare_position_swapped
from forgeai.pipeline.optimizer import run_critic_optimizer
from forgeai.pipeline.reporter import render_requirements_md, save_run_artifacts
from forgeai.schemas.models import (
    AgentDefinition,
    BudgetState,
    CorpusInventory,
    EvalCase,
    IterationScorecard,
    JudgeVerdict,
    OptimizationChange,
    RequirementsDoc,
    TournamentCandidateResult,
)
from forgeai.runtime.agent_runner import AgentRunner


@dataclass
class FactoryRunResult:
    output_dir: Path
    blocked_by_groundability: bool
    requirements: RequirementsDoc
    agent_def: Optional[AgentDefinition] = None
    eval_cases: list[EvalCase] = field(default_factory=list)
    scorecards: list[IterationScorecard] = field(default_factory=list)
    changes: list[OptimizationChange] = field(default_factory=list)
    final_verdicts: list[JudgeVerdict] = field(default_factory=list)
    tournament_results: list[TournamentCandidateResult] = field(default_factory=list)
    budget: Optional[BudgetState] = None


def _select_stratified_subset(eval_cases: list[EvalCase], limit: int) -> list[EvalCase]:
    by_cat: dict[str, list[EvalCase]] = {}
    for c in eval_cases:
        by_cat.setdefault(c.category, []).append(c)
    subset: list[EvalCase] = []
    idx = 0
    while len(subset) < min(limit, len(eval_cases)):
        added = False
        for cat in ("answerable", "multi_doc", "out_of_scope", "edge_case"):
            items = by_cat.get(cat, [])
            if idx < len(items):
                subset.append(items[idx])
                added = True
                if len(subset) >= limit:
                    break
        if not added:
            break
        idx += 1
    return subset


def run_prompt_tournament(
    llm: LLMClient,
    base_agent: AgentDefinition,
    requirements: RequirementsDoc,
    eval_cases: list[EvalCase],
    sample_size: int = 8,
    use_llm_judge: bool = True,
) -> tuple[AgentDefinition, list[TournamentCandidateResult]]:
    """Stretch Goal: Test 3 candidate system prompts and pick the winner with position-swapped pairwise judging."""
    candidates = generate_prompt_candidates(llm, base_agent, requirements)
    subset = _select_stratified_subset(eval_cases, sample_size)
    if not subset or len(candidates) <= 1:
        return base_agent, []

    base_runner = AgentRunner(agent_def=base_agent, llm=llm, docs_dir=base_agent.docs_dir)
    candidate_answers: dict[str, dict[str, str]] = {}
    candidate_scores: dict[str, list[JudgeVerdict]] = {}

    for sname, sprompt in candidates:
        cand_agent = copy.deepcopy(base_agent)
        cand_agent.system_prompt = sprompt
        cand_agent.prompt_strategy_name = sname
        cand_runner = AgentRunner(
            agent_def=cand_agent,
            llm=llm,
            docs_dir=base_agent.docs_dir,
            loaded_docs=base_runner.loaded_docs,
            inventory=base_runner.inventory,
        )
        verdicts: list[JudgeVerdict] = []
        ans_map: dict[str, str] = {}
        for case in subset:
            resp = cand_runner.run_turn(case.question)
            ans_map[case.case_id] = resp.answer
            verdicts.append(
                evaluate_single_case(llm, case, resp, cand_agent, use_llm_judge=use_llm_judge)
            )
        candidate_answers[sname] = ans_map
        candidate_scores[sname] = verdicts

    # Pairwise position-swapped comparison between top-2 candidates on non-refusal cases
    wins = {s: 0 for s, _ in candidates}
    ties = {s: 0 for s, _ in candidates}
    consistent_checks = 0
    total_pairwise_checks = 0

    ranked_prelim = sorted(
        [s for s, _ in candidates],
        key=lambda s: (
            sum(v.score for v in candidate_scores[s]) / max(1, len(candidate_scores[s])),
            sum(1 for v in candidate_scores[s] if v.passed) / max(1, len(candidate_scores[s])),
        ),
        reverse=True,
    )
    if use_llm_judge and len(ranked_prelim) >= 2:
        na, nb = ranked_prelim[0], ranked_prelim[1]
        pw_cases = [c for c in subset if not c.expected_refusal][:2] or subset[:2]
        for case in pw_cases:
            pw = pairwise_compare_position_swapped(
                llm,
                case,
                candidate_answers[na][case.case_id],
                candidate_answers[nb][case.case_id],
            )
            total_pairwise_checks += 1
            if pw["consistent"]:
                consistent_checks += 1
            if pw["winner"] == "A":
                wins[na] += 1
            elif pw["winner"] == "B":
                wins[nb] += 1
            else:
                ties[na] += 1
                ties[nb] += 1

    cons_rate = round(consistent_checks / max(1, total_pairwise_checks), 3) if total_pairwise_checks else 1.0

    results: list[TournamentCandidateResult] = []
    for sname, sprompt in candidates:
        v_list = candidate_scores[sname]
        pass_rate = round(sum(1 for v in v_list if v.passed) / max(1, len(v_list)), 4)
        mean_score = round(sum(v.score for v in v_list) / max(1, len(v_list)), 4)
        results.append(
            TournamentCandidateResult(
                strategy_name=sname,
                system_prompt=sprompt,
                pass_rate=pass_rate,
                mean_score=mean_score,
                pairwise_wins=wins[sname],
                pairwise_ties=ties[sname],
                position_consistent_rate=cons_rate,
            )
        )

    results.sort(key=lambda r: (r.mean_score, r.pass_rate, r.pairwise_wins), reverse=True)
    winner = results[0]
    winning_agent = copy.deepcopy(base_agent)
    winning_agent.system_prompt = winner.system_prompt
    winning_agent.prompt_strategy_name = winner.strategy_name
    return winning_agent, results


def save_blocked_groundability_artifacts(
    out_path: Path,
    requirements: RequirementsDoc,
) -> Path:
    """Persist requirements and groundability block report when generation halts early."""
    out_path.mkdir(parents=True, exist_ok=True)
    (out_path / "requirements.json").write_text(requirements.model_dump_json(indent=2), encoding="utf-8")
    (out_path / "requirements.md").write_text(render_requirements_md(requirements), encoding="utf-8")
    blocked_md = (
        "# ForgeAI Groundability Guard — Generation Blocked\n\n"
        f"- **Status:** `{requirements.groundability.status}`\n"
        f"- **Human Checkpoint:** `{requirements.human_checkpoint_status}`\n"
        f"- **Summary:** {requirements.groundability.summary}\n\n"
        "## Unsupported Capabilities Flagged\n"
        + "\n".join(f"- {u}" for u in requirements.groundability.unsupported_topics)
        + "\n\nForgeAI halted before agent generation to prevent building an agent that hallucinates unsupported gaps.\n"
    )
    (out_path / "groundability_blocked.md").write_text(blocked_md, encoding="utf-8")
    return out_path


def run_factory_from_requirements(
    requirements: RequirementsDoc,
    inventory: CorpusInventory,
    loaded_docs: list[LoadedDocument],
    output_dir: str | Path,
    llm: LLMClient,
    budget_config: FactoryBudgetConfig,
    use_llm_judge: bool = True,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> FactoryRunResult:
    """Execute post-intake stages (generate -> eval -> tournament -> optimize -> save) for CLI and UI."""
    out_path = Path(output_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    def _log(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    _log("3/6 Generating initial declarative Agent Definition & tool selection...")
    agent_def = generate_agent_definition(llm=llm, requirements=requirements, inventory=inventory)

    _log(f"4/6 Auto-generating >= {budget_config.num_eval_cases} grounded evaluation cases...")
    eval_cases = generate_eval_set(
        llm=llm,
        requirements=requirements,
        agent_def=agent_def,
        inventory=inventory,
        loaded_docs=loaded_docs,
        total_cases=budget_config.num_eval_cases,
    )

    tournament_results: list[TournamentCandidateResult] = []
    if budget_config.tournament_enabled and llm.remaining_budget_fraction() > 0.30:
        _log("5/6 Running Prompt Tournament (3 candidate prompts + position-swapped pairwise judge)...")
        try:
            agent_def, tournament_results = run_prompt_tournament(
                llm=llm,
                base_agent=agent_def,
                requirements=requirements,
                eval_cases=eval_cases,
                sample_size=budget_config.tournament_sample_size,
                use_llm_judge=use_llm_judge,
            )
        except BudgetExceededError as exc:
            llm.budget.stopped_reason = f"Tournament stopped early due to budget: {exc}"

    _log("6/6 Running Critic-Optimizer loop (max 3 targeted iterations)...")
    final_agent, scorecards, changes, final_verdicts = run_critic_optimizer(
        llm=llm,
        initial_agent=agent_def,
        eval_cases=eval_cases,
        budget_cfg=budget_config,
        use_llm_judge=use_llm_judge,
        progress_cb=_log,
    )

    save_run_artifacts(
        output_dir=out_path,
        requirements=requirements,
        agent_def=final_agent,
        eval_cases=eval_cases,
        scorecards=scorecards,
        changes=changes,
        final_verdicts=final_verdicts,
        budget=llm.budget,
        tournament_results=tournament_results,
    )
    _log(f"Done! Artifacts saved to {out_path}")

    return FactoryRunResult(
        output_dir=out_path,
        blocked_by_groundability=False,
        requirements=requirements,
        agent_def=final_agent,
        eval_cases=eval_cases,
        scorecards=scorecards,
        changes=changes,
        final_verdicts=final_verdicts,
        tournament_results=tournament_results,
        budget=llm.budget,
    )


def run_factory(
    brief: str,
    docs_dir: str | Path,
    output_dir: str | Path,
    llm_config: Optional[LLMConfig] = None,
    budget_config: Optional[FactoryBudgetConfig] = None,
    llm_client: Optional[LLMClient] = None,
    unattended: bool = True,
    strict_groundability: bool = False,
    use_llm_judge: bool = True,
    ask_fn: Optional[Callable[[int, str, str], str]] = None,
    checkpoint_fn: Optional[Callable[[RequirementsDoc], RequirementsDoc]] = None,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> FactoryRunResult:
    """Run the full ForgeAI autonomous agent factory pipeline end-to-end."""
    b_cfg = budget_config or FactoryBudgetConfig()
    budget = BudgetState(max_tokens=b_cfg.max_tokens, max_seconds=b_cfg.max_seconds)
    llm = llm_client or LLMClient(config=llm_config or LLMConfig(), budget=budget)
    if llm_client is not None and budget_config is not None:
        llm.budget.max_tokens = b_cfg.max_tokens
        llm.budget.max_seconds = b_cfg.max_seconds
    llm.reset_timer()

    out_path = Path(output_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    def _log(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    _log("1/6 Inspecting document corpus...")
    inventory, loaded_docs = inspect_and_load_corpus(docs_dir)

    _log("2/6 Running Intake Interviewer & Groundability Guard...")
    requirements = run_intake(
        llm=llm,
        brief=brief,
        inventory=inventory,
        loaded_docs=loaded_docs,
        unattended=unattended,
        strict_groundability=strict_groundability,
        ask_fn=ask_fn,
        checkpoint_fn=checkpoint_fn,
    )

    if not requirements.groundability.proceed_allowed or requirements.human_checkpoint_status == "rejected":
        save_blocked_groundability_artifacts(out_path, requirements)
        _log("Blocked by Groundability Guard at requirements stage. Artifacts saved.")
        return FactoryRunResult(
            output_dir=out_path,
            blocked_by_groundability=True,
            requirements=requirements,
            budget=llm.budget,
        )

    return run_factory_from_requirements(
        requirements=requirements,
        inventory=inventory,
        loaded_docs=loaded_docs,
        output_dir=out_path,
        llm=llm,
        budget_config=b_cfg,
        use_llm_judge=use_llm_judge,
        progress_cb=progress_cb,
    )
