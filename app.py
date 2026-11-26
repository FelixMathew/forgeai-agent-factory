"""ForgeAI Streamlit Web UI — Factory, Chat Runner, Quality Inspector, and Regression Lab."""

from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from forgeai.config import DEFAULT_DEMOS_DIR, DEFAULT_RUNS_DIR, PROJECT_ROOT, FactoryBudgetConfig, LLMConfig
from forgeai.ingestion.loader import inspect_and_load_corpus
from forgeai.llm.client import LLMClient
from forgeai.pipeline.baseline import compare_factory_vs_human
from forgeai.pipeline.eval_generator import generate_eval_set
from forgeai.pipeline.generator import generate_agent_definition
from forgeai.pipeline.intake import run_intake
from forgeai.pipeline.optimizer import run_critic_optimizer
from forgeai.pipeline.orchestrator import run_prompt_tournament
from forgeai.pipeline.regression import render_regression_md, run_regression_check
from forgeai.pipeline.reporter import render_requirements_md, save_run_artifacts
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import (
    AgentDefinition,
    BudgetState,
    EvalCase,
    IterationScorecard,
    JudgeVerdict,
    OptimizationChange,
    RequirementsDoc,
)

st.set_page_config(
    page_title="ForgeAI — The Agent That Builds Agents",
    page_icon="⚒️",
    layout="wide",
)


def _get_secret(key: str, default: str) -> str:
    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return env_val
    local_secrets = PROJECT_ROOT / ".streamlit" / "secrets.toml"
    home_secrets = Path.home() / ".streamlit" / "secrets.toml"
    if local_secrets.exists() or home_secrets.exists():
        try:
            if key in st.secrets:
                return str(st.secrets[key])
        except Exception:
            pass
    return default


def _discover_artifact_dirs() -> list[Path]:
    found: list[Path] = []
    for base in (DEFAULT_DEMOS_DIR, DEFAULT_RUNS_DIR):
        if not base.exists():
            continue
        for p in sorted(base.rglob("agent_definition.json")):
            found.append(p.parent)
    return found


def _build_llm_from_sidebar() -> tuple[LLMConfig, FactoryBudgetConfig]:
    with st.sidebar:
        st.title("⚒️ ForgeAI Control")
        st.caption("Autonomous Agent Factory & QA Harness")

        default_provider = _get_secret("FORGEAI_PROVIDER", "ollama")
        provider = st.selectbox(
            "LLM Provider",
            options=["ollama", "openai_compatible"],
            index=0 if default_provider == "ollama" else 1,
            help="Use local Ollama for offline/unattended open models, or OpenAI-compatible (Groq / OpenRouter / HF Inference) for cloud hosting.",
        )
        if provider == "ollama":
            base_url = st.text_input("Ollama Base URL", value=_get_secret("FORGEAI_BASE_URL", "http://localhost:11434"))
            model = st.text_input("Agent / Generator Model", value=_get_secret("FORGEAI_MODEL", "qwen2.5:3b"))
            judge_model = st.text_input("Judge Model (Isolation)", value=_get_secret("FORGEAI_JUDGE_MODEL", model))
            api_key = "ollama"
        else:
            base_url = st.text_input(
                "API Base URL",
                value=_get_secret("FORGEAI_BASE_URL", "https://api.groq.com/openai/v1"),
            )
            model = st.text_input("Model ID", value=_get_secret("FORGEAI_MODEL", "llama-3.1-8b-instant"))
            judge_model = st.text_input("Judge Model ID", value=_get_secret("FORGEAI_JUDGE_MODEL", model))
            api_key = st.text_input("API Key", value=_get_secret("FORGEAI_API_KEY", ""), type="password")

        if st.button("Check LLM Connection", use_container_width=True):
            cfg = LLMConfig(provider=provider, base_url=base_url, model=model, judge_model=judge_model, api_key=api_key or "none")
            ok, msg = LLMClient(cfg).health_check()
            if ok:
                st.success(msg)
            else:
                st.error(msg)

        st.divider()
        st.subheader("Budget & Factory Settings")
        max_tokens = st.number_input("Max Token Budget", min_value=20000, max_value=500000, value=180000, step=10000)
        max_seconds = st.number_input("Max Time Budget (sec)", min_value=60, max_value=3600, value=900, step=60)
        max_iters = st.slider("Max Critic-Optimizer Iterations", 1, 3, 3)
        num_evals = st.slider("Auto-Generated Eval Cases", 20, 32, 22)
        tournament_on = st.checkbox("Enable Prompt Tournament (3 Candidates)", value=True)
        use_llm_judge = st.checkbox("Enable Hardened LLM-as-Judge", value=True)

    llm_cfg = LLMConfig(
        provider=provider,
        base_url=base_url,
        model=model,
        judge_model=judge_model or model,
        api_key=api_key or "none",
    )
    budget_cfg = FactoryBudgetConfig(
        max_tokens=int(max_tokens),
        max_seconds=float(max_seconds),
        max_iterations=int(max_iters),
        num_eval_cases=int(num_evals),
        tournament_enabled=bool(tournament_on),
    )
    st.session_state["use_llm_judge"] = use_llm_judge
    return llm_cfg, budget_cfg


llm_cfg, budget_cfg = _build_llm_from_sidebar()
use_llm_judge = bool(st.session_state.get("use_llm_judge", True))

st.title("ForgeAI — Autonomous Agent Factory")
st.markdown(
    "Takes a **one-paragraph brief + document folder**, interviews & checks **groundability**, "
    "synthesizes a **declarative RAG+Tool agent**, auto-generates **>=20 verified evals**, "
    "runs a **Critic–Optimizer loop**, and ships an **honest quality report**."
)

tab_factory, tab_chat, tab_report, tab_lab = st.tabs(
    ["🏭 Factory Builder", "💬 Generic Chat Runner", "📊 Scorecard & Honest Report", "🧪 Regression & Baseline Lab"]
)

# ---------------------------------------------------------------------------
# TAB 1: FACTORY BUILDER
# ---------------------------------------------------------------------------
with tab_factory:
    col1, col2 = st.columns([1.2, 1.0])
    with col1:
        source_mode = st.radio(
            "Input Source",
            ["Upload Documents + Enter Brief", "Load Existing Demo Folder"],
            horizontal=True,
        )
        if source_mode == "Load Existing Demo Folder":
            demo_choices = [p for p in sorted(DEFAULT_DEMOS_DIR.iterdir()) if p.is_dir() and (p / "docs").exists()] if DEFAULT_DEMOS_DIR.exists() else []
            if demo_choices:
                picked_demo = st.selectbox("Select Demo Folder", demo_choices, format_func=lambda p: p.name)
                default_brief = (picked_demo / "brief.txt").read_text(encoding="utf-8").strip() if (picked_demo / "brief.txt").exists() else ""
                brief_input = st.text_area("One-Paragraph Brief", value=default_brief, height=130)
                docs_path_str = str(picked_demo / "docs")
                run_name = st.text_input("Output Run Name", value=f"{picked_demo.name}_ui")
            else:
                st.warning("No demo folders found under demos/.")
                brief_input = ""
                docs_path_str = ""
                run_name = "custom_run"
        else:
            brief_input = st.text_area(
                "One-Paragraph Brief",
                placeholder="Example: I need an assistant that answers HR policy questions for shore staff based on our leave, travel expense, and conduct policies.",
                height=130,
            )
            uploaded_files = st.file_uploader(
                "Upload Source Documents (PDF, CSV, TXT, MD, JSON)",
                type=["pdf", "csv", "txt", "md", "json"],
                accept_multiple_files=True,
            )
            run_name = st.text_input("Workspace Run Name", value=f"run_{int(time.time())}")
            docs_path_str = ""
            if uploaded_files:
                upload_dir = DEFAULT_RUNS_DIR / run_name / "docs"
                upload_dir.mkdir(parents=True, exist_ok=True)
                for uf in uploaded_files:
                    (upload_dir / uf.name).write_bytes(uf.getvalue())
                docs_path_str = str(upload_dir)
                st.success(f"Uploaded {len(uploaded_files)} file(s) to `{upload_dir}`.")

    with col2:
        st.subheader("Execution Mode")
        mode_choice = st.radio(
            "Pipeline Mode",
            ["Unattended Autonomous Run", "Interactive (Intake Q&A + Human Checkpoint)"],
        )
        strict_guard = st.checkbox("Strict Groundability Guard (block even on partial gaps)", value=False)
        st.info(
            "**Tool Registry Available:** `csv_lookup`, `calculator`, `open_meteo` (keyless HTTP), `current_date`. "
            "ForgeAI attaches **only** the tools the brief actually needs."
        )

    if mode_choice == "Unattended Autonomous Run":
        if st.button("🚀 Build & Optimize Agent (Unattended)", type="primary"):
            if not brief_input.strip() or not docs_path_str:
                st.error("Please provide both a brief and documents.")
            else:
                out_dir = DEFAULT_RUNS_DIR / run_name / "artifacts"
                status_box = st.status("Running ForgeAI Autonomous Pipeline...", expanded=True)
                budget = BudgetState(max_tokens=budget_cfg.max_tokens, max_seconds=budget_cfg.max_seconds)
                llm = LLMClient(config=llm_cfg, budget=budget)
                llm.reset_timer()
                try:
                    inv, loaded_docs = inspect_and_load_corpus(docs_path_str)
                    status_box.write(f"Loaded {inv.total_files} files ({inv.total_chars:,} chars).")
                    req = run_intake(
                        llm, brief_input.strip(), inv, loaded_docs,
                        unattended=True, strict_groundability=strict_guard,
                    )
                    if not req.groundability.proceed_allowed:
                        out_dir.mkdir(parents=True, exist_ok=True)
                        (out_dir / "requirements.json").write_text(req.model_dump_json(indent=2), encoding="utf-8")
                        (out_dir / "requirements.md").write_text(render_requirements_md(req), encoding="utf-8")
                        status_box.update(label="Blocked by Groundability Guard!", state="error")
                        st.error(f"Groundability Guard halted generation: {req.groundability.summary}")
                        st.markdown(render_requirements_md(req))
                    else:
                        status_box.write(f"Groundability: `{req.groundability.status}`. Generating agent & tools...")
                        agent_def = generate_agent_definition(llm, req, inv)
                        status_box.write(f"Selected tools: `{agent_def.tools}`. Generating >= {budget_cfg.num_eval_cases} eval cases...")
                        eval_cases = generate_eval_set(llm, req, agent_def, inv, loaded_docs, total_cases=budget_cfg.num_eval_cases)
                        t_results = []
                        if budget_cfg.tournament_enabled:
                            status_box.write("Running 3-prompt tournament (position-swapped pairwise judge)...")
                            agent_def, t_results = run_prompt_tournament(
                                llm, agent_def, req, eval_cases,
                                sample_size=budget_cfg.tournament_sample_size, use_llm_judge=use_llm_judge,
                            )
                        status_box.write("Running Critic–Optimizer loop (max 3 iterations)...")
                        final_agent, scorecards, changes, verdicts = run_critic_optimizer(
                            llm, agent_def, eval_cases, budget_cfg, use_llm_judge=use_llm_judge,
                            progress_cb=lambda m: status_box.write(m),
                        )
                        save_run_artifacts(out_dir, req, final_agent, eval_cases, scorecards, changes, verdicts, llm.budget, t_results)
                        st.session_state["active_artifact_dir"] = str(out_dir)
                        status_box.update(label="ForgeAI Build Complete!", state="complete")
                        st.success(f"Agent built & verified! Final Pass Rate: {scorecards[-1].overall_pass_rate:.1%}. Artifacts saved to `{out_dir}`.")
                except Exception as exc:
                    status_box.update(label="Build Failed", state="error")
                    st.error(f"Error: {exc}")
    else:
        # Interactive Intake + Human Checkpoint flow in Streamlit session_state
        if st.button("Step 1: Run Intake Interviewer & Groundability Guard"):
            if not brief_input.strip() or not docs_path_str:
                st.error("Please provide both a brief and documents.")
            else:
                llm = LLMClient(config=llm_cfg)
                inv, loaded_docs = inspect_and_load_corpus(docs_path_str)
                req = run_intake(llm, brief_input.strip(), inv, loaded_docs, unattended=True, strict_groundability=strict_guard)
                st.session_state["pending_req"] = req.model_dump()
                st.session_state["pending_docs_dir"] = docs_path_str
                st.session_state["pending_out_dir"] = str(DEFAULT_RUNS_DIR / run_name / "artifacts")

        if "pending_req" in st.session_state:
            req_obj = RequirementsDoc.model_validate(st.session_state["pending_req"])
            st.subheader("Human Checkpoint — Review & Edit Requirements")
            if not req_obj.groundability.proceed_allowed:
                st.error(f"Groundability Guard Blocked Generation ({req_obj.groundability.status}): {req_obj.groundability.summary}")
                st.markdown(render_requirements_md(req_obj))
            else:
                if req_obj.groundability.status == "PARTIAL_FLAGGED":
                    st.warning(f"Partial Groundability Gaps Flagged: {req_obj.groundability.unsupported_topics}")
                with st.form("human_checkpoint_form"):
                    if req_obj.clarifying_qa:
                        st.markdown("**Intake Clarifying Questions (<= 5):**")
                        edited_qas = []
                        for qi, qa in enumerate(req_obj.clarifying_qa):
                            ans_val = st.text_input(f"Q{qi + 1}: {qa.question}", value=qa.answer, key=f"qa_edit_{qi}")
                            edited_qas.append((qa.question, ans_val))
                    else:
                        edited_qas = []
                    edited_scope = st.text_area("Scope", value=req_obj.scope)
                    edited_audience = st.text_input("Audience", value=req_obj.audience)
                    edited_tone = st.text_input("Tone", value=req_obj.tone)
                    edited_must_ans = st.text_area("Must-Answer Topics (one per line)", value="\n".join(req_obj.must_answer_topics))
                    edited_must_ref = st.text_area("Must-Refuse Topics (one per line)", value="\n".join(req_obj.must_refuse_topics))
                    approve_btn = st.form_submit_button("✅ Approve & Generate Tested Agent", type="primary")
                if approve_btn:
                    if edited_qas:
                        from forgeai.schemas.models import ClarifyingQA
                        req_obj.clarifying_qa = [
                            ClarifyingQA(question=q, answer=a.strip() or "N/A", source="user")
                            for q, a in edited_qas
                        ]
                    req_obj.scope = edited_scope
                    req_obj.audience = edited_audience
                    req_obj.tone = edited_tone
                    req_obj.must_answer_topics = [x.strip() for x in edited_must_ans.splitlines() if x.strip()]
                    req_obj.must_refuse_topics = [x.strip() for x in edited_must_ref.splitlines() if x.strip()]
                    req_obj.human_checkpoint_status = "edited"
                    out_dir = Path(st.session_state["pending_out_dir"])
                    docs_p = st.session_state["pending_docs_dir"]
                    with st.status("Generating, Evaluating & Optimizing Approved Agent...", expanded=True) as sb:
                        budget = BudgetState(max_tokens=budget_cfg.max_tokens, max_seconds=budget_cfg.max_seconds)
                        llm = LLMClient(config=llm_cfg, budget=budget)
                        inv, loaded_docs = inspect_and_load_corpus(docs_p)
                        agent_def = generate_agent_definition(llm, req_obj, inv)
                        eval_cases = generate_eval_set(llm, req_obj, agent_def, inv, loaded_docs, total_cases=budget_cfg.num_eval_cases)
                        t_results = []
                        if budget_cfg.tournament_enabled:
                            agent_def, t_results = run_prompt_tournament(llm, agent_def, req_obj, eval_cases, sample_size=budget_cfg.tournament_sample_size, use_llm_judge=use_llm_judge)
                        final_agent, scorecards, changes, verdicts = run_critic_optimizer(llm, agent_def, eval_cases, budget_cfg, use_llm_judge=use_llm_judge, progress_cb=lambda m: sb.write(m))
                        save_run_artifacts(out_dir, req_obj, final_agent, eval_cases, scorecards, changes, verdicts, llm.budget, t_results)
                        st.session_state["active_artifact_dir"] = str(out_dir)
                        sb.update(label="Approved Agent Built!", state="complete")
                        st.success(f"Built & verified! Pass rate: {scorecards[-1].overall_pass_rate:.1%}")


# ---------------------------------------------------------------------------
# TAB 2: GENERIC CHAT RUNNER
# ---------------------------------------------------------------------------
with tab_chat:
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No built agents found yet. Build one in the Factory tab or run a demo first.")
    else:
        default_idx = 0
        active_str = st.session_state.get("active_artifact_dir")
        if active_str:
            for i, d in enumerate(art_dirs):
                if str(d) == active_str:
                    default_idx = i
                    break

        selected_dir = st.selectbox(
            "Select Built Agent Artifacts",
            art_dirs,
            index=default_idx,
            format_func=lambda p: f"{p.parent.name} ({p.name})",
        )
        def_path = selected_dir / "agent_definition.json"
        agent_def = AgentDefinition.model_validate_json(def_path.read_text(encoding="utf-8"))

        with st.expander("Inspect Declarative Agent Definition & Attached Tools"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**Name:** {agent_def.name} (`v{agent_def.version}`)")
                st.markdown(f"**Tools Attached:** `{agent_def.tools or ['NONE (Pure RAG)']}`")
                st.json(agent_def.retrieval_config.model_dump())
            with c2:
                st.markdown("**System Prompt:**")
                st.code(agent_def.system_prompt, language="markdown")

        chat_key = f"chat_history::{selected_dir}"
        if chat_key not in st.session_state:
            st.session_state[chat_key] = []

        if st.button("Clear Conversation"):
            st.session_state[chat_key] = []

        for turn in st.session_state[chat_key]:
            with st.chat_message(turn["role"]):
                st.markdown(turn["content"])
                if turn.get("meta"):
                    with st.expander("Evidence, Citations & Tool Trace"):
                        st.json(turn["meta"])

        prompt_q = st.chat_input("Ask this generated agent a question...")
        if prompt_q:
            st.session_state[chat_key].append({"role": "user", "content": prompt_q})
            with st.chat_message("user"):
                st.markdown(prompt_q)

            with st.chat_message("assistant"):
                with st.spinner("Retrieving & generating grounded response..."):
                    llm = LLMClient(config=llm_cfg)
                    runner = AgentRunner.from_definition_file(def_path, llm=llm)
                    hist_plain = [{"role": m["role"], "content": m["content"]} for m in st.session_state[chat_key][:-1]]
                    resp = runner.run_turn(prompt_q, chat_history=hist_plain)
                st.markdown(resp.answer)
                meta = {
                    "citations": resp.citations,
                    "refused": resp.refused,
                    "contract_compliant": resp.contract_compliant,
                    "latency_seconds": resp.latency_seconds,
                    "tool_calls": resp.tool_calls_made,
                    "retrieved_chunks": [
                        {"source": c["source_file"], "section": c["section_label"], "score": c["score"], "snippet": c["text"][:220]}
                        for c in resp.retrieved_chunks
                    ],
                }
                with st.expander("Evidence, Citations & Tool Trace"):
                    st.json(meta)
                st.session_state[chat_key].append({"role": "assistant", "content": resp.answer, "meta": meta})


# ---------------------------------------------------------------------------
# TAB 3: SCORECARD & HONEST REPORT
# ---------------------------------------------------------------------------
with tab_report:
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No completed agent artifacts found yet.")
    else:
        rep_dir = st.selectbox(
            "Select Run to Inspect",
            art_dirs,
            format_func=lambda p: f"{p.parent.name}/{p.name}",
            key="rep_dir_select",
        )
        sc_path = rep_dir / "scorecard.json"
        verdicts_path = rep_dir / "final_verdicts.json"
        report_path = rep_dir / "final_report.md"

        if sc_path.exists():
            sc_data = json.loads(sc_path.read_text(encoding="utf-8"))
            df_sc = pd.DataFrame(sc_data)
            latest = sc_data[-1]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Final Pass Rate", f"{latest['overall_pass_rate']:.1%}", f"{latest['passed_cases']}/{latest['total_cases']} passed")
            m2.metric("Mean Composite Score", f"{latest['mean_score']:.3f}")
            m3.metric("Grounding Rate", f"{latest['grounding_rate']:.1%}")
            m4.metric("Refusal Accuracy", f"{latest['refusal_accuracy']:.1%}")

            st.subheader("Per-Iteration Improvement Trajectory")
            chart_df = df_sc[["label", "overall_pass_rate", "mean_score", "grounding_rate", "refusal_accuracy"]].set_index("label")
            st.line_chart(chart_df)
            st.dataframe(df_sc, use_container_width=True)

        if verdicts_path.exists():
            v_data = json.loads(verdicts_path.read_text(encoding="utf-8"))
            st.subheader("Per-Case Eval Inspector")
            df_v = pd.DataFrame(
                [
                    {
                        "Case ID": v["case_id"],
                        "Category": v["category"],
                        "Passed": v["passed"],
                        "Score": v["score"],
                        "Failure Category": v["failure_category"] or "—",
                        "Question": v["question"],
                        "Explanation": v["explanation"],
                    }
                    for v in v_data
                ]
            )
            st.dataframe(df_v, use_container_width=True)

        if report_path.exists():
            with st.expander("Full Honest Quality Report (Markdown)", expanded=True):
                st.markdown(report_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# TAB 4: REGRESSION & BASELINE LAB
# ---------------------------------------------------------------------------
with tab_lab:
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No built runs available yet.")
    else:
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Factory vs Human Baseline")
            baseline_comp_files = list(DEFAULT_DEMOS_DIR.rglob("baseline_comparison.md")) if DEFAULT_DEMOS_DIR.exists() else []
            if baseline_comp_files:
                for bcf in baseline_comp_files:
                    with st.expander(f"Committed Comparison: {bcf.parent.parent.name}", expanded=True):
                        st.markdown(bcf.read_text(encoding="utf-8"))
            target_art = st.selectbox("Run Fresh Baseline Comparison On", art_dirs, format_func=lambda p: p.parent.name, key="base_art")
            human_def_file = st.file_uploader("Upload Human Baseline agent_definition.json", type=["json"], key="hum_up")
            if st.button("Run Head-to-Head Baseline Eval") and human_def_file:
                tmp_h = target_art / "uploaded_human_baseline.json"
                tmp_h.write_bytes(human_def_file.getvalue())
                llm = LLMClient(config=llm_cfg)
                with st.spinner("Evaluating Factory vs Human Baseline..."):
                    res = compare_factory_vs_human(target_art, tmp_h, llm=llm, use_llm_judge=use_llm_judge)
                st.markdown((target_art / "baseline_comparison.md").read_text(encoding="utf-8"))

        with col_b:
            st.subheader("Regression Mode (Docs Changed)")
            reg_art = st.selectbox("Select Original Agent Artifacts", art_dirs, format_func=lambda p: p.parent.name, key="reg_art")
            mod_files = st.file_uploader(
                "Upload Updated Document Set",
                type=["pdf", "csv", "txt", "md", "json"],
                accept_multiple_files=True,
                key="reg_files",
            )
            if st.button("Run Regression Suite") and mod_files:
                reg_docs_dir = DEFAULT_RUNS_DIR / f"reg_{int(time.time())}" / "docs"
                reg_docs_dir.mkdir(parents=True, exist_ok=True)
                for mf in mod_files:
                    (reg_docs_dir / mf.name).write_bytes(mf.getvalue())
                llm = LLMClient(config=llm_cfg)
                with st.spinner("Re-indexing updated corpus & running saved eval set..."):
                    rep = run_regression_check(reg_art, reg_docs_dir, llm=llm, use_llm_judge=use_llm_judge)
                st.markdown(render_regression_md(rep))
