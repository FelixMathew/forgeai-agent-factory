"""ForgeAI Typer CLI: build (interactive or unattended), chat, eval, regress, compare-baseline, ui."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from forgeai.config import DEFAULT_RUNS_DIR, FactoryBudgetConfig, LLMConfig
from forgeai.llm.client import LLMClient
from forgeai.pipeline.baseline import compare_factory_vs_human
from forgeai.pipeline.orchestrator import run_factory
from forgeai.pipeline.regression import run_regression_check
from forgeai.pipeline.reporter import render_requirements_md
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import BudgetState, RequirementsDoc

app = typer.Typer(
    name="forgeai",
    help="ForgeAI: Autonomous Agent Factory — generates, evaluates, diagnoses, and ships tested agents.",
    add_completion=False,
)
console = Console()


def _build_llm_config(
    provider: Optional[str],
    model: Optional[str],
    judge_model: Optional[str],
    base_url: Optional[str],
    api_key: Optional[str],
) -> LLMConfig:
    cfg = LLMConfig()
    if provider:
        cfg.provider = provider
    if model:
        cfg.model = model
        if not judge_model:
            cfg.judge_model = model
    if judge_model:
        cfg.judge_model = judge_model
    if base_url:
        cfg.base_url = base_url
    if api_key:
        cfg.api_key = api_key
    return cfg


def _interactive_ask(idx: int, question: str, default_ans: str) -> str:
    console.print(f"\n[bold cyan]Clarifying Question {idx}/5:[/bold cyan] {question}")
    console.print(f"[dim]Press Enter to accept default: {default_ans}[/dim]")
    return typer.prompt("Your answer", default="", show_default=False)


def _interactive_checkpoint(req: RequirementsDoc) -> RequirementsDoc:
    console.print(Panel(render_requirements_md(req), title="Human Checkpoint — Review Requirements", border_style="yellow"))
    choice = typer.prompt("Action: [a]pprove / [e]dit fields / [c]ancel", default="a").strip().lower()
    if choice.startswith("c"):
        req.human_checkpoint_status = "rejected"
        return req
    if choice.startswith("e"):
        req.scope = typer.prompt("Scope", default=req.scope)
        req.audience = typer.prompt("Audience", default=req.audience)
        req.tone = typer.prompt("Tone", default=req.tone)
        extra_refuse = typer.prompt("Add extra must-refuse topic (optional)", default="", show_default=False)
        if extra_refuse.strip():
            req.must_refuse_topics.append(extra_refuse.strip())
        req.human_checkpoint_status = "edited"
        return req
    req.human_checkpoint_status = "approved"
    return req


@app.command("check-llm")
def check_llm(
    provider: Optional[str] = typer.Option(None, help="ollama or openai_compatible"),
    model: Optional[str] = typer.Option(None, help="Model name (e.g. qwen2.5:3b)"),
    base_url: Optional[str] = typer.Option(None, help="Provider base URL"),
    api_key: Optional[str] = typer.Option(None, help="API key if openai_compatible"),
) -> None:
    """Verify connection to the configured LLM provider and model."""
    cfg = _build_llm_config(provider, model, None, base_url, api_key)
    ok, msg = LLMClient(cfg).health_check()
    if ok:
        console.print(f"[bold green]OK:[/bold green] {msg}")
    else:
        console.print(f"[bold red]ERROR:[/bold red] {msg}")
        raise typer.Exit(code=1)


@app.command("build")
def build_agent(
    docs: Path = typer.Option(..., "--docs", exists=True, file_okay=False, help="Folder of source documents"),
    brief: Optional[str] = typer.Option(None, "--brief", help="One-paragraph brief describing the desired agent"),
    brief_file: Optional[Path] = typer.Option(None, "--brief-file", exists=True, help="Path to text file containing brief"),
    out: Optional[Path] = typer.Option(None, "--out", help="Output artifacts directory"),
    unattended: bool = typer.Option(False, "--unattended", help="Run end-to-end without blocking on prompts"),
    strict_groundability: bool = typer.Option(False, "--strict-groundability", help="Block generation even on partial groundability gaps"),
    provider: Optional[str] = typer.Option(None, help="ollama or openai_compatible"),
    model: Optional[str] = typer.Option(None, help="Model name"),
    judge_model: Optional[str] = typer.Option(None, help="Separate model for Judge (self-preference isolation)"),
    base_url: Optional[str] = typer.Option(None, help="LLM base URL"),
    api_key: Optional[str] = typer.Option(None, help="LLM API key"),
    max_tokens: Optional[int] = typer.Option(None, help="Token budget per factory run (default: env or 180000)"),
    max_seconds: Optional[float] = typer.Option(None, help="Wall-clock budget in seconds (default: env or 900)"),
    max_iterations: int = typer.Option(3, min=1, max=3, help="Max Critic-Optimizer iterations (<=3)"),
    num_evals: int = typer.Option(22, min=20, help="Number of auto-generated eval cases (>=20)"),
    no_tournament: bool = typer.Option(False, help="Disable prompt tournament stretch stage"),
    no_llm_judge: bool = typer.Option(False, help="Use deterministic-only checks instead of LLM-as-judge"),
) -> None:
    """Run ForgeAI end-to-end from a brief + documents folder to a tested agent & honest report."""
    if not brief and not brief_file:
        console.print("[red]Provide either --brief or --brief-file.[/red]")
        raise typer.Exit(code=2)
    brief_text = brief_file.read_text(encoding="utf-8").strip() if brief_file else str(brief).strip()
    output_dir = out or (DEFAULT_RUNS_DIR / docs.name)

    llm_cfg = _build_llm_config(provider, model, judge_model, base_url, api_key)
    budget_cfg = FactoryBudgetConfig(
        max_iterations=max_iterations,
        num_eval_cases=num_evals,
        tournament_enabled=not no_tournament,
    )
    if max_tokens is not None:
        budget_cfg.max_tokens = max_tokens
    if max_seconds is not None:
        budget_cfg.max_seconds = max_seconds

    ok, msg = LLMClient(llm_cfg).health_check()
    if not ok:
        console.print(f"[bold red]LLM check failed:[/bold red] {msg}")
        raise typer.Exit(code=1)

    console.print(Panel(f"[bold]Brief:[/bold] {brief_text}\n[bold]Docs:[/bold] {docs}\n[bold]Model:[/bold] {llm_cfg.model} ({llm_cfg.provider})", title="ForgeAI Autonomous Factory"))

    try:
        result = run_factory(
            brief=brief_text,
            docs_dir=docs,
            output_dir=output_dir,
            llm_config=llm_cfg,
            budget_config=budget_cfg,
            unattended=unattended,
            strict_groundability=strict_guard,
            use_llm_judge=not no_llm_judge,
            ask_fn=None if unattended else _interactive_ask,
            checkpoint_fn=None if unattended else _interactive_checkpoint,
            progress_cb=lambda m: console.print(f"[cyan]->[/cyan] {m}"),
        )
    except Exception as exc:
        console.print(f"[bold red]Build failed:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if result.blocked_by_groundability:
        console.print(
            Panel(
                f"[bold red]Generation Blocked at Requirements Stage[/bold red]\n"
                f"Status: {result.requirements.groundability.status}\n"
                f"{result.requirements.groundability.summary}\n"
                f"Artifacts saved to: {result.output_dir}",
                border_style="red",
            )
        )
        raise typer.Exit(code=3)

    assert result.agent_def is not None
    from forgeai.pipeline.optimizer import compute_scorecard
    final_sc = compute_scorecard(0, "delivered", result.final_verdicts)
    table = Table(title="ForgeAI Final Quality Summary")
    table.add_column("Metric", style="bold")
    table.add_column("Value")
    table.add_row("Agent Name", f"{result.agent_def.name} (`{result.agent_def.agent_id}`)")
    table.add_row("Attached Tools", ", ".join(result.agent_def.tools) or "None (Pure RAG)")
    table.add_row("Prompt Strategy", result.agent_def.prompt_strategy_name)
    table.add_row("Final Pass Rate", f"{final_sc.overall_pass_rate:.1%} ({final_sc.passed_cases}/{final_sc.total_cases})")
    table.add_row("Mean Score", f"{final_sc.mean_score:.3f}")
    table.add_row("Grounding Rate", f"{final_sc.grounding_rate:.1%}")
    table.add_row("Refusal Accuracy", f"{final_sc.refusal_accuracy:.1%}")
    table.add_row("Artifacts Saved", str(result.output_dir))
    console.print(table)


@app.command("chat")
def chat_agent(
    definition: Path = typer.Option(..., "--definition", "-d", exists=True, help="Path to agent_definition.json"),
    docs: Optional[Path] = typer.Option(None, "--docs", help="Optional override docs folder"),
    provider: Optional[str] = typer.Option(None),
    model: Optional[str] = typer.Option(None),
    base_url: Optional[str] = typer.Option(None),
    api_key: Optional[str] = typer.Option(None),
) -> None:
    """Generic runnable chat CLI that loads any produced agent_definition.json."""
    llm_cfg = _build_llm_config(provider, model, None, base_url, api_key)
    ok_cfg, cfg_err = llm_cfg.validate()
    if not ok_cfg:
        console.print(f"[bold red]Invalid LLM config:[/bold red] {cfg_err}")
        raise typer.Exit(code=1)
    # Interactive chat sessions are multi-turn user dialogues, not factory build runs
    chat_budget = BudgetState(max_tokens=10_000_000, max_seconds=86_400.0)
    llm = LLMClient(llm_cfg, budget=chat_budget)
    try:
        runner = AgentRunner.from_definition_file(definition, llm=llm, docs_dir=docs)
    except Exception as exc:
        console.print(f"[bold red]Failed to load agent:[/bold red] {exc}")
        raise typer.Exit(code=1)

    console.print(
        Panel(
            f"[bold]{runner.agent_def.name}[/bold] (v{runner.agent_def.version})\n"
            f"Tools: {runner.agent_def.tools or 'None (RAG only)'} | Docs: {runner.docs_dir}\n"
            "Type 'exit' or 'quit' to stop.",
            title="ForgeAI Chat Runner",
            border_style="green",
        )
    )
    history: list[dict[str, str]] = []
    while True:
        try:
            q = typer.prompt("\nYou")
        except (EOFError, KeyboardInterrupt):
            break
        if q.strip().lower() in {"exit", "quit", "q"}:
            break
        try:
            resp = runner.run_turn(q, chat_history=history)
        except Exception as exc:
            console.print(f"[bold red]Chat error:[/bold red] {exc}")
            continue
        history.append({"role": "user", "content": q})
        history.append({"role": "assistant", "content": resp.answer})
        console.print(Panel(resp.answer, title=f"Agent (citations={resp.citations}, refused={resp.refused}, {resp.latency_seconds:.2f}s)"))
        if resp.tool_calls_made:
            console.print(f"[dim]Tool calls: {json.dumps(resp.tool_calls_made, default=str)[:400]}[/dim]")


@app.command("eval")
def cli_eval(
    definition: Path = typer.Option(..., "--definition", "-d", exists=True, help="Path to agent_definition.json"),
    eval_set: Path = typer.Option(..., "--eval-set", "-e", exists=True, help="Path to eval_set.json"),
    docs: Optional[Path] = typer.Option(None, "--docs", help="Optional override docs folder"),
    out: Optional[Path] = typer.Option(None, "--out", help="Optional output JSON for verdicts"),
    no_llm_judge: bool = typer.Option(False, help="Run deterministic checks only"),
    provider: Optional[str] = typer.Option(None),
    model: Optional[str] = typer.Option(None),
    base_url: Optional[str] = typer.Option(None),
    api_key: Optional[str] = typer.Option(None),
) -> None:
    """Evaluate any saved agent_definition.json against a saved eval_set.json."""
    from forgeai.pipeline.optimizer import compute_scorecard, evaluate_agent
    from forgeai.schemas.models import EvalCase

    llm_cfg = _build_llm_config(provider, model, None, base_url, api_key)
    ok_cfg, cfg_err = llm_cfg.validate()
    if not ok_cfg:
        console.print(f"[bold red]Invalid LLM config:[/bold red] {cfg_err}")
        raise typer.Exit(code=1)
    llm = LLMClient(llm_cfg)
    try:
        runner = AgentRunner.from_definition_file(definition, llm=llm, docs_dir=docs)
        cases = [EvalCase.model_validate(x) for x in json.loads(eval_set.read_text(encoding="utf-8"))]
        verdicts = evaluate_agent(runner, cases, llm=llm, use_llm_judge=not no_llm_judge)
    except Exception as exc:
        console.print(f"[bold red]Evaluation failed:[/bold red] {exc}")
        raise typer.Exit(code=1)
    sc = compute_scorecard(0, "standalone_eval", verdicts)
    console.print(
        f"[bold]Pass Rate:[/bold] {sc.overall_pass_rate:.1%} ({sc.passed_cases}/{sc.total_cases}) | "
        f"[bold]Mean Score:[/bold] {sc.mean_score:.3f} | [bold]Grounding:[/bold] {sc.grounding_rate:.1%} | "
        f"[bold]Refusal Acc:[/bold] {sc.refusal_accuracy:.1%}"
    )
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps([v.model_dump() for v in verdicts], indent=2), encoding="utf-8")
        console.print(f"Saved verdicts to {out}")


@app.command("compare-baseline")
def cli_compare_baseline(
    artifacts: Path = typer.Option(..., "--artifacts", exists=True, help="Factory run artifacts directory"),
    human_def: Path = typer.Option(..., "--human-def", exists=True, help="Hand-written human baseline agent JSON"),
    docs: Optional[Path] = typer.Option(None, "--docs", help="Optional docs folder override"),
    provider: Optional[str] = typer.Option(None),
    model: Optional[str] = typer.Option(None),
    base_url: Optional[str] = typer.Option(None),
    api_key: Optional[str] = typer.Option(None),
) -> None:
    """Compare ForgeAI's generated agent against a hand-written baseline on identical evals."""
    llm_cfg = _build_llm_config(provider, model, None, base_url, api_key)
    ok_cfg, cfg_err = llm_cfg.validate()
    if not ok_cfg:
        console.print(f"[bold red]Invalid LLM config:[/bold red] {cfg_err}")
        raise typer.Exit(code=1)
    llm = LLMClient(llm_cfg)
    try:
        res = compare_factory_vs_human(artifacts, human_def, llm=llm, docs_dir=docs)
    except Exception as exc:
        console.print(f"[bold red]Baseline comparison failed:[/bold red] {exc}")
        raise typer.Exit(code=1)
    fs = res["factory_scorecard"]
    hs = res["human_scorecard"]
    console.print(
        f"[bold]Factory:[/bold] {fs['overall_pass_rate']:.1%} (score={fs['mean_score']:.3f}) | "
        f"[bold]Human:[/bold] {hs['overall_pass_rate']:.1%} (score={hs['mean_score']:.3f}) | "
        f"Saved baseline_comparison.md in {artifacts}"
    )


@app.command("regress")
def cli_regress(
    artifacts: Path = typer.Option(..., "--artifacts", exists=True, help="Original factory run artifacts directory"),
    new_docs: Path = typer.Option(..., "--new-docs", exists=True, help="Updated document folder"),
    out: Optional[Path] = typer.Option(None, "--out", help="Where to save regression report"),
    provider: Optional[str] = typer.Option(None),
    model: Optional[str] = typer.Option(None),
    base_url: Optional[str] = typer.Option(None),
    api_key: Optional[str] = typer.Option(None),
) -> None:
    """Regression mode: re-run saved eval_set.json when documents change and report what broke."""
    llm_cfg = _build_llm_config(provider, model, None, base_url, api_key)
    ok_cfg, cfg_err = llm_cfg.validate()
    if not ok_cfg:
        console.print(f"[bold red]Invalid LLM config:[/bold red] {cfg_err}")
        raise typer.Exit(code=1)
    llm = LLMClient(llm_cfg)
    try:
        rep = run_regression_check(artifacts, new_docs, llm=llm, output_path=out)
    except Exception as exc:
        console.print(f"[bold red]Regression check failed:[/bold red] {exc}")
        raise typer.Exit(code=1)
    console.print(Panel(rep.summary, title="ForgeAI Regression Check"))


@app.command("ui")
def launch_ui(port: int = typer.Option(8501, help="Streamlit port")) -> None:
    """Launch the ForgeAI Streamlit Web UI."""
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path), "--server.port", str(port)], check=False)


if __name__ == "__main__":
    app()
