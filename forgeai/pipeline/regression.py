"""Stretch Goal: Regression mode when documents change against an existing eval set."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from forgeai.ingestion.loader import inspect_and_load_corpus
from forgeai.llm.client import LLMClient
from forgeai.pipeline.judge import evaluate_single_case
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import (
    AgentDefinition,
    EvalCase,
    JudgeVerdict,
    RegressionCaseDiff,
    RegressionReport,
)


def run_regression_check(
    artifacts_dir: str | Path,
    new_docs_dir: str | Path,
    llm: LLMClient,
    output_path: Optional[str | Path] = None,
    use_llm_judge: bool = True,
) -> RegressionReport:
    """Re-run saved eval_set.json against updated documents and report what broke or improved."""
    art_dir = Path(artifacts_dir).resolve()
    agent_def = AgentDefinition.model_validate_json(
        (art_dir / "agent_definition.json").read_text(encoding="utf-8")
    )
    eval_cases = [
        EvalCase.model_validate(item)
        for item in json.loads((art_dir / "eval_set.json").read_text(encoding="utf-8"))
    ]
    before_verdicts = {
        v["case_id"]: JudgeVerdict.model_validate(v)
        for v in json.loads((art_dir / "final_verdicts.json").read_text(encoding="utf-8"))
    }

    # Re-index updated docs into a fresh AgentRunner
    new_docs_path = Path(new_docs_dir).resolve()
    updated_agent = agent_def.model_copy(update={"docs_dir": str(new_docs_path)})
    inventory, loaded_docs = inspect_and_load_corpus(new_docs_path)
    runner = AgentRunner(
        agent_def=updated_agent,
        llm=llm,
        docs_dir=new_docs_path,
        loaded_docs=loaded_docs,
        inventory=inventory,
    )

    after_verdicts: list[JudgeVerdict] = []
    for case in eval_cases:
        resp = runner.run_turn(case.question)
        after_verdicts.append(
            evaluate_single_case(llm, case, resp, updated_agent, use_llm_judge=use_llm_judge)
        )

    broken: list[RegressionCaseDiff] = []
    fixed: list[RegressionCaseDiff] = []
    unchanged_fail: list[RegressionCaseDiff] = []
    unchanged_pass = 0

    for av in after_verdicts:
        bv = before_verdicts.get(av.case_id)
        b_pass = bv.passed if bv else False
        b_score = bv.score if bv else 0.0
        b_fail = bv.failure_category if bv else None

        if b_pass and not av.passed:
            change_type = "regression_broken"
        elif not b_pass and av.passed:
            change_type = "fixed"
        elif not b_pass and not av.passed:
            change_type = "unchanged_fail"
        else:
            change_type = "unchanged_pass"
            unchanged_pass += 1
            continue

        diff = RegressionCaseDiff(
            case_id=av.case_id,
            category=av.category,
            question=av.question,
            before_passed=b_pass,
            after_passed=av.passed,
            before_score=b_score,
            after_score=av.score,
            change_type=change_type,  # type: ignore[arg-type]
            before_failure=b_fail,
            after_failure=av.failure_category,
            explanation=av.explanation,
        )
        if change_type == "regression_broken":
            broken.append(diff)
        elif change_type == "fixed":
            fixed.append(diff)
        else:
            unchanged_fail.append(diff)

    before_rate = round(
        sum(1 for v in before_verdicts.values() if v.passed) / max(1, len(before_verdicts)), 4
    )
    after_rate = round(
        sum(1 for v in after_verdicts if v.passed) / max(1, len(after_verdicts)), 4
    )
    delta = round(after_rate - before_rate, 4)

    summary = (
        f"Regression Check against `{new_docs_path.name}`: pass rate {before_rate:.1%} -> {after_rate:.1%} "
        f"({delta:+.1%}). Broken: {len(broken)}, Fixed: {len(fixed)}, Unchanged Pass: {unchanged_pass}, Unchanged Fail: {len(unchanged_fail)}."
    )
    report = RegressionReport(
        baseline_pass_rate=before_rate,
        after_pass_rate=after_rate,
        delta_pass_rate=delta,
        broken_cases=broken,
        fixed_cases=fixed,
        unchanged_fail_cases=unchanged_fail,
        unchanged_pass_count=unchanged_pass,
        summary=summary,
    )

    out_dir = Path(output_path) if output_path else art_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "regression_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    (out_dir / "regression_report.md").write_text(render_regression_md(report), encoding="utf-8")
    return report


def render_regression_md(report: RegressionReport) -> str:
    lines = [
        "# ForgeAI Regression Report",
        "",
        f"- **Baseline Pass Rate:** {report.baseline_pass_rate:.1%}",
        f"- **Updated Corpus Pass Rate:** {report.after_pass_rate:.1%}",
        f"- **Delta:** {report.delta_pass_rate:+.1%}",
        f"- **Summary:** {report.summary}",
        "",
        f"## Regressions Broken ({len(report.broken_cases)})",
    ]
    if not report.broken_cases:
        lines.append("No previously passing cases broke.")
    for c in report.broken_cases:
        lines.append(
            f"- **`{c.case_id}` ({c.category})**: {c.question} | score {c.before_score:.2f} -> {c.after_score:.2f} | "
            f"new failure: `{c.after_failure}` ({c.explanation})"
        )

    lines.extend(["", f"## Previously Failing Cases Now Fixed ({len(report.fixed_cases)})"])
    if not report.fixed_cases:
        lines.append("None.")
    for c in report.fixed_cases:
        lines.append(f"- **`{c.case_id}` ({c.category})**: {c.question} | score {c.before_score:.2f} -> {c.after_score:.2f}")

    lines.extend(["", f"## Unchanged Failing Cases ({len(report.unchanged_fail_cases)})"])
    for c in report.unchanged_fail_cases:
        lines.append(f"- **`{c.case_id}` ({c.category})**: {c.question} | failure: `{c.after_failure}`")

    return "\n".join(lines) + "\n"
