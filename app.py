"""ForgeAI Streamlit Web UI — Enterprise Autonomous Agent Factory & QA Harness."""

from __future__ import annotations

import importlib
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from forgeai.config import DEFAULT_DEMOS_DIR, DEFAULT_RUNS_DIR, PROJECT_ROOT, FactoryBudgetConfig, LLMConfig
from forgeai.ingestion.loader import inspect_and_load_corpus
from forgeai.llm.client import LLMClient
from forgeai.pipeline.baseline import compare_factory_vs_human
from forgeai.pipeline.intake import run_intake
from forgeai.pipeline.orchestrator import (
    run_factory_from_requirements,
    save_blocked_groundability_artifacts,
)
from forgeai.pipeline.regression import render_regression_md, run_regression_check
from forgeai.pipeline.reporter import compute_scorecard, render_requirements_md
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import (
    AgentDefinition,
    BudgetState,
    ClarifyingQA,
    JudgeVerdict,
    RequirementsDoc,
)
from forgeai.tools.registry import TOOL_REGISTRY

for _ui_mod in ("forgeai.ui.theme", "forgeai.ui.components", "forgeai.ui"):
    if _ui_mod in sys.modules:
        importlib.reload(sys.modules[_ui_mod])

from forgeai.ui import (
    ICONS,
    get_logo_path,
    inject_enterprise_css,
    render_card_header,
    render_cta_meta,
    render_hero_header,
    render_inline_hint,
    render_section_label,
    render_sidebar_brand,
    render_sidebar_section_label,
    render_tool_registry_panel,
    render_topbar_context,
)

_PAGE_LOGO = get_logo_path()

st.set_page_config(
    page_title="ForgeAI — Autonomous Agent Factory",
    page_icon=str(_PAGE_LOGO) if _PAGE_LOGO else "F",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_enterprise_css()

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # Matches [server] maxUploadSize = 25


def _sanitize_run_name(name: str, fallback: str = "custom_run") -> str:
    """Restrict workspace run directory names to safe single-segment slugs."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip()).strip("._")
    return cleaned or fallback


def _safe_upload_name(raw_name: str) -> str:
    """Strip any directory components from browser-provided upload filenames."""
    base = Path(raw_name).name
    return re.sub(r"[^A-Za-z0-9._ -]+", "_", base) or "uploaded_file"


def _get_secret(key: str, default: str) -> str:
    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return env_val
    try:
        local_secrets = PROJECT_ROOT / ".streamlit" / "secrets.toml"
        home_secrets = Path.home() / ".streamlit" / "secrets.toml"
        if (local_secrets.exists() or home_secrets.exists()) and key in st.secrets:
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


def _run_llm_health_check(cfg: LLMConfig) -> dict:
    ok, msg = LLMClient(cfg).health_check()
    res = {"ok": ok, "message": msg, "provider": cfg.provider, "model": cfg.model}
    st.session_state["llm_health"] = res
    return res


def _build_sidebar() -> tuple[LLMConfig, FactoryBudgetConfig, str]:
    if "nav_section" not in st.session_state:
        st.session_state["nav_section"] = "Agent Factory"

    with st.sidebar:
        render_sidebar_brand()

        with st.container(key="forge_nav_wrap"):
            nav_items = [
                ("Agent Factory", ":material/layers:"),
                ("Runs & History", ":material/history:"),
                ("Reports", ":material/bar_chart:"),
                ("Tools Registry", ":material/grid_view:"),
            ]
            for idx, (item, mat_icon) in enumerate(nav_items):
                is_active = st.session_state["nav_section"] == item
                wrap_key = "forge_nav_active" if is_active else f"forge_nav_idle_{idx}"
                with st.container(key=wrap_key):
                    if st.button(
                        item,
                        icon=mat_icon,
                        key=f"nav_btn_{item}",
                        type="primary" if is_active else "secondary",
                        width="stretch",
                    ):
                        st.session_state["nav_section"] = item
                        st.rerun()

        st.divider()
        render_sidebar_section_label("Configuration", icon_key="cpu")

        default_provider = _get_secret("FORGEAI_PROVIDER", "ollama")
        provider = st.selectbox(
            "LLM Provider",
            options=["ollama", "openai_compatible"],
            index=0 if default_provider == "ollama" else 1,
            key="cfg_provider",
            help="Use local Ollama for offline/unattended open models, or OpenAI-compatible (Groq / OpenRouter / HF Inference) for cloud hosting.",
        )

        if provider == "ollama":
            base_url = st.text_input(
                "Ollama Base URL",
                value=_get_secret("FORGEAI_BASE_URL", "http://localhost:11434"),
                key="cfg_ollama_url",
            )
            model = st.text_input(
                "Agent / Generator Model",
                value=_get_secret("FORGEAI_MODEL", "qwen2.5:3b"),
                key="cfg_ollama_model",
            )
            judge_model = st.text_input(
                "Judge Model (Isolation)",
                value=_get_secret("FORGEAI_JUDGE_MODEL", model),
                key="cfg_ollama_judge",
            )
            api_key = "ollama"
        else:
            base_url = st.text_input(
                "API Base URL",
                value=_get_secret("FORGEAI_BASE_URL", "https://api.groq.com/openai/v1"),
                key="cfg_compat_url",
            )
            model = st.text_input(
                "Model ID",
                value=_get_secret("FORGEAI_MODEL", "llama-3.1-8b-instant"),
                key="cfg_compat_model",
            )
            judge_model = st.text_input(
                "Judge Model ID",
                value=_get_secret("FORGEAI_JUDGE_MODEL", model),
                key="cfg_compat_judge",
            )
            server_api_key = _get_secret("FORGEAI_API_KEY", "").strip()
            st.session_state.pop("cfg_compat_key", None)
            if server_api_key:
                api_key = server_api_key
            else:
                api_key = st.text_input(
                    "API Key",
                    value="",
                    type="password",
                    placeholder="Enter API key",
                    key="cfg_compat_key_input",
                ).strip()

        with st.container(key="forge_conn_wrap"):
            check_clicked = st.button(
                "Check LLM Connection",
                icon=":material/link:",
                key="btn_check_llm",
                width="stretch",
            )

        if check_clicked:
            cfg_check = LLMConfig(
                provider=provider,
                base_url=base_url,
                model=model,
                judge_model=judge_model or model,
                api_key="ollama" if provider == "ollama" else api_key,
            )
            with st.spinner("Checking LLM endpoint..."):
                res = _run_llm_health_check(cfg_check)
            if res["ok"]:
                st.success(res["message"])
            else:
                st.error(res["message"])

        st.divider()
        render_sidebar_section_label("Budget & Factory Settings", icon_key="sliders")

        max_tokens = st.number_input(
            "Max Token Budget",
            min_value=20000,
            max_value=500000,
            value=180000,
            step=10000,
            key="cfg_max_tokens",
        )
        max_seconds = st.number_input(
            "Max Time Budget (sec)",
            min_value=60,
            max_value=3600,
            value=900,
            step=60,
            key="cfg_max_seconds",
        )
        max_iters = st.slider(
            "Max Critic-Optimizer Iterations",
            min_value=1,
            max_value=3,
            value=3,
            key="cfg_max_iters",
        )
        with st.expander("Eval & Judge Options", expanded=False, icon=":material/verified_user:"):
            num_evals = st.slider(
                "Auto-Generated Eval Cases",
                min_value=20,
                max_value=32,
                value=22,
                key="cfg_num_evals",
            )
            tournament_on = st.checkbox(
                "Enable Prompt Tournament (3 Candidates)",
                value=True,
                key="cfg_tournament",
            )
            use_llm_judge = st.checkbox(
                "Enable Hardened LLM-as-Judge",
                value=True,
                key="cfg_llm_judge",
            )

    llm_cfg = LLMConfig(
        provider=provider,
        base_url=base_url,
        model=model,
        judge_model=judge_model or model,
        api_key="ollama" if provider == "ollama" else api_key,
    )
    budget_cfg = FactoryBudgetConfig(
        max_tokens=int(max_tokens),
        max_seconds=float(max_seconds),
        max_iterations=int(max_iters),
        num_eval_cases=int(num_evals),
        tournament_enabled=bool(tournament_on),
    )
    st.session_state["use_llm_judge"] = use_llm_judge
    return llm_cfg, budget_cfg, str(st.session_state["nav_section"])


@st.dialog("ForgeAI — Quick Guide & Troubleshooting", width="large", icon=":material/help:")
def _open_help_dialog() -> None:
    st.markdown(
        "**Autonomous Agent Factory Pipeline**\n"
        "1. **Intake & Groundability Guard:** Inspects your corpus, asks up to 5 clarifying questions, and blocks ungrounded briefs before generation.\n"
        "2. **Agent Generator + Defect Guard:** Emits a declarative `agent_definition.json` and attaches only tools justified by the brief and files.\n"
        "3. **Eval Generator:** Synthesizes `>= 20` source-verified cases (answerable, multi-doc, out-of-scope, and edge cases).\n"
        "4. **Hardened Judge + Critic-Optimizer:** Runs up to 3 targeted optimization passes with automatic regression rollback.\n"
        "5. **Honest Report & Chat Runner:** Produces per-case diagnostics and a live test console."
    )
    st.markdown("**CLI Quickstart**")
    st.code(
        'python -m forgeai check-llm\n'
        'python -m forgeai build --docs demos/demo_1_hr_policy/docs --brief-file demos/demo_1_hr_policy/brief.txt --unattended',
        language="bash",
    )
    st.caption(
        "Tip: In One-Paragraph Brief, describe what the assistant should answer from your uploaded files "
        "(pasting an unrelated question triggers the Groundability Guard)."
    )
    st.divider()
    q1, q2, q3 = st.columns(3)
    with q1:
        if st.button("Open Tools Registry", key="help_go_tools", width="stretch"):
            st.session_state["nav_section"] = "Tools Registry"
            st.rerun()
    with q2:
        if st.button("Open Runs & History", key="help_go_runs", width="stretch"):
            st.session_state["nav_section"] = "Runs & History"
            st.rerun()
    with q3:
        if st.button("Open Reports", key="help_go_reports", width="stretch"):
            st.session_state["nav_section"] = "Reports"
            st.rerun()


def _render_top_bar(llm_cfg: LLMConfig) -> None:
    health_state = st.session_state.get("llm_health")
    if health_state and (
        health_state.get("provider") != llm_cfg.provider or health_state.get("model") != llm_cfg.model
    ):
        health_state = None

    if health_state is None:
        status_key = "forge_status_unchecked"
        status_label = f"{llm_cfg.provider} · {llm_cfg.model}"
        status_text = "Not checked yet — click Verify Connection Now."
    elif health_state.get("ok"):
        status_key = "forge_status_ok"
        status_label = f"{llm_cfg.provider} · {llm_cfg.model}"
        status_text = f"Connected: {health_state['message']}"
    else:
        status_key = "forge_status_err"
        status_label = f"{llm_cfg.provider} · {llm_cfg.model}"
        status_text = f"Offline: {health_state['message']}"

    with st.container(key="forge_topbar"):
        col_context, col_status, col_help, col_deploy = st.columns([4.6, 2.9, 1.15, 1.35], gap="small")
        with col_context:
            render_topbar_context(st.session_state.get("nav_section", "Agent Factory"))

        with col_status:
            with st.container(key=status_key):
                with st.popover(status_label, width="stretch"):
                    st.markdown(f"**Status:** {status_text}")
                    st.markdown(f"**Provider:** `{llm_cfg.provider}`")
                    st.markdown(f"**Base URL:** `{llm_cfg.base_url}`")
                    st.markdown(f"**Model:** `{llm_cfg.model}`")
                    st.markdown(f"**Judge Model:** `{llm_cfg.judge_model}`")
                    if health_state:
                        if health_state.get("ok"):
                            st.success(health_state["message"])
                        else:
                            st.error(health_state["message"])
                    if st.button("Verify Connection Now", key="topbar_verify_btn", width="stretch"):
                        with st.spinner("Testing connection..."):
                            _run_llm_health_check(llm_cfg)
                        st.rerun()

        with col_help:
            if st.button("Help", icon=":material/help:", key="btn_topbar_help", width="stretch"):
                _open_help_dialog()

        with col_deploy:
            with st.container(key="forge_deploy_wrap"):
                with st.popover("Deploy", icon=":material/rocket_launch:", width="stretch"):
                    st.markdown("**Deploy ForgeAI / Built Agent**")
                    st.caption("Run locally, in Docker, or on Streamlit Community Cloud.")
                    st.code("streamlit run app.py --server.port 8501", language="bash")
                    st.code("docker build -t forgeai . && docker run -p 8501:8501 forgeai", language="bash")
                    active_dir = st.session_state.get("active_artifact_dir")
                    export_dir = Path(active_dir) if active_dir else None
                    if not (export_dir and (export_dir / "agent_definition.json").exists()):
                        discovered = _discover_artifact_dirs()
                        export_dir = discovered[0] if discovered else None
                    if export_dir and (export_dir / "agent_definition.json").exists():
                        def_bytes = (export_dir / "agent_definition.json").read_bytes()
                        st.download_button(
                            f"Export {export_dir.parent.name} Definition",
                            data=def_bytes,
                            file_name=f"{export_dir.parent.name}_agent_definition.json",
                            mime="application/json",
                            key="deploy_export_def_btn",
                            width="stretch",
                        )
                    else:
                        st.caption("Build an agent first to export `agent_definition.json`.")

    st.markdown('<div class="forge-topbar-divider"></div>', unsafe_allow_html=True)


def _render_factory_builder_tab(llm_cfg: LLMConfig, budget_cfg: FactoryBudgetConfig, use_llm_judge: bool) -> None:
    if "default_run_name" not in st.session_state:
        st.session_state["default_run_name"] = f"run_{int(time.time())}"

    col1, col2 = st.columns([0.55, 0.45], gap="large")

    # ---------------- Left Panel: Define Your Agent ----------------
    with col1:
        with st.container(border=True):
            render_card_header(
                "doc",
                "Define Your Agent",
                "Provide the brief, source materials, and workspace details.",
            )
            source_mode = st.radio(
                "Input Source",
                ["Upload Documents + Enter Brief", "Load Existing Demo Folder"],
                horizontal=True,
                key="factory_source_mode",
            )

            if source_mode == "Load Existing Demo Folder":
                demo_choices = (
                    [p for p in sorted(DEFAULT_DEMOS_DIR.iterdir()) if p.is_dir() and (p / "docs").exists()]
                    if DEFAULT_DEMOS_DIR.exists()
                    else []
                )
                if demo_choices:
                    picked_demo = st.selectbox(
                        "Select Demo Folder",
                        demo_choices,
                        format_func=lambda p: p.name,
                        key="factory_demo_select",
                    )
                    default_brief = (
                        (picked_demo / "brief.txt").read_text(encoding="utf-8").strip()
                        if (picked_demo / "brief.txt").exists()
                        else ""
                    )
                    brief_input = st.text_area(
                        "One-Paragraph Brief",
                        value=default_brief,
                        height=130,
                        key=f"brief_demo_{picked_demo.name}",
                    )
                    docs_path_str = str(picked_demo / "docs")
                    run_name = st.text_input(
                        "Output Run Name",
                        value=f"{picked_demo.name}_ui",
                        key=f"run_demo_{picked_demo.name}",
                    )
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
                    key="factory_brief_upload",
                )
                render_section_label(
                    "Upload Source Documents",
                    "PDF, CSV, TXT, MD, JSON · Up to 25 MB per file",
                    icon_key="upload",
                )
                uploaded_files = st.file_uploader(
                    "Upload Source Documents",
                    type=["pdf", "csv", "txt", "md", "json"],
                    accept_multiple_files=True,
                    label_visibility="collapsed",
                    key="factory_file_uploader",
                )
                run_name = st.text_input(
                    "Workspace Run Name",
                    value=st.session_state["default_run_name"],
                    key="factory_run_name",
                )
                docs_path_str = ""
                if uploaded_files:
                    oversized = [uf.name for uf in uploaded_files if len(uf.getvalue()) > MAX_UPLOAD_BYTES]
                    if oversized:
                        st.error(f"File(s) exceed the 25 MB limit: {', '.join(oversized)}")
                    else:
                        safe_run = _sanitize_run_name(run_name, st.session_state["default_run_name"])
                        upload_dir = DEFAULT_RUNS_DIR / safe_run / "docs"
                        upload_dir.mkdir(parents=True, exist_ok=True)
                        # Keep upload folder strictly synchronized to currently selected files
                        current_names = {_safe_upload_name(uf.name) for uf in uploaded_files}
                        for existing in upload_dir.iterdir():
                            if existing.is_file() and existing.name not in current_names:
                                existing.unlink()
                        for uf in uploaded_files:
                            (upload_dir / _safe_upload_name(uf.name)).write_bytes(uf.getvalue())
                        docs_path_str = str(upload_dir)
                        st.success(f"Uploaded {len(uploaded_files)} file(s) to `{upload_dir}`.")

    # ---------------- Right Panel: Execution Mode ----------------
    with col2:
        with st.container(border=True):
            render_card_header(
                "play",
                "Execution Mode",
                "Choose how the agent should run and be evaluated.",
            )
            with st.container(key="forge_mode_radio"):
                mode_choice = st.radio(
                    "Pipeline Mode",
                    options=[
                        "Unattended Autonomous Run",
                        "Interactive (Intake Q&A + Human Checkpoint)",
                    ],
                    captions=[
                        "Fully automatic agent build, optimization, and evaluation.",
                        "Stepwise run with intake questions and human validation.",
                    ],
                    key="factory_pipeline_mode",
                )

            with st.container(key="forge_guard_box"):
                strict_guard = st.checkbox(
                    "Strict Groundability Guard",
                    value=False,
                    key="factory_strict_guard",
                )
                render_inline_hint("Block even on partial evidence gaps.", icon_key="shield_check")

            render_tool_registry_panel(
                [
                    f"{name} (keyless HTTP)" if name == "open_meteo" else name
                    for name in TOOL_REGISTRY
                ]
            )

    # ---------------- Primary Action Row ----------------
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    cta_col, meta_col = st.columns([0.32, 0.68], gap="medium")

    if mode_choice == "Unattended Autonomous Run":
        with cta_col:
            with st.container(key="forge_cta_wrap"):
                run_unattended_clicked = st.button(
                    "Build & Optimize Agent",
                    icon=":material/rocket_launch:",
                    type="primary",
                    key="btn_build_unattended",
                    width="stretch",
                )
        with meta_col:
            render_cta_meta()

        if run_unattended_clicked:
            ok_cfg, cfg_err = llm_cfg.validate()
            if not ok_cfg:
                st.error(f"Invalid LLM configuration: {cfg_err}")
            elif not brief_input.strip() or not docs_path_str:
                st.error("Please provide both a brief and source documents.")
            else:
                out_dir = DEFAULT_RUNS_DIR / _sanitize_run_name(run_name) / "artifacts"
                status_box = st.status("Running ForgeAI Autonomous Pipeline...", expanded=True)
                budget = BudgetState(max_tokens=budget_cfg.max_tokens, max_seconds=budget_cfg.max_seconds)
                llm = LLMClient(config=llm_cfg, budget=budget)
                llm.reset_timer()
                try:
                    inv, loaded_docs = inspect_and_load_corpus(docs_path_str)
                    for warn_msg in inv.warnings:
                        status_box.warning(warn_msg)
                    status_box.write(f"Loaded {inv.total_files} files ({inv.total_chars:,} chars).")
                    req = run_intake(
                        llm,
                        brief_input.strip(),
                        inv,
                        loaded_docs,
                        unattended=True,
                        strict_groundability=strict_guard,
                    )
                    if not req.groundability.proceed_allowed:
                        save_blocked_groundability_artifacts(out_dir, req)
                        status_box.update(label="Blocked by Groundability Guard", state="error")
                        st.error(f"Groundability Guard halted generation: {req.groundability.summary}")
                        st.markdown(render_requirements_md(req))
                    else:
                        status_box.write(f"Groundability: `{req.groundability.status}`. Building & optimizing agent...")
                        res = run_factory_from_requirements(
                            requirements=req,
                            inventory=inv,
                            loaded_docs=loaded_docs,
                            output_dir=out_dir,
                            llm=llm,
                            budget_config=budget_cfg,
                            use_llm_judge=use_llm_judge,
                            progress_cb=lambda m: status_box.write(m),
                        )
                        st.session_state["active_artifact_dir"] = str(out_dir)
                        delivered_sc = compute_scorecard(0, "delivered", res.final_verdicts)
                        status_box.update(label="ForgeAI Build Complete", state="complete")
                        st.success(
                            f"Agent built & verified. Final Pass Rate: {delivered_sc.overall_pass_rate:.1%} "
                            f"({delivered_sc.passed_cases}/{delivered_sc.total_cases}). Artifacts saved to `{out_dir}`."
                        )
                except Exception as exc:
                    status_box.update(label="Build Failed", state="error")
                    st.error(f"Error: {exc}")
    else:
        with cta_col:
            with st.container(key="forge_cta_wrap"):
                step1_clicked = st.button(
                    "Build & Optimize Agent",
                    icon=":material/rocket_launch:",
                    type="primary",
                    key="btn_step1_intake",
                    width="stretch",
                )
        with meta_col:
            st.markdown(
                f'<div class="forge-cta-meta">{ICONS["check_circle"]}'
                "<span>Step 1: Intake Interviewer &amp; Groundability Guard before generation</span></div>",
                unsafe_allow_html=True,
            )

        if step1_clicked:
            ok_cfg, cfg_err = llm_cfg.validate()
            if not ok_cfg:
                st.error(f"Invalid LLM configuration: {cfg_err}")
            elif not brief_input.strip() or not docs_path_str:
                st.error("Please provide both a brief and source documents.")
            else:
                try:
                    with st.spinner("Inspecting documents & running Intake Interviewer..."):
                        budget = BudgetState(max_tokens=budget_cfg.max_tokens, max_seconds=budget_cfg.max_seconds)
                        llm = LLMClient(config=llm_cfg, budget=budget)
                        inv, loaded_docs = inspect_and_load_corpus(docs_path_str)
                        for warn_msg in inv.warnings:
                            st.warning(warn_msg)
                        req = run_intake(
                            llm,
                            brief_input.strip(),
                            inv,
                            loaded_docs,
                            unattended=True,
                            strict_groundability=strict_guard,
                        )
                        pending_out = DEFAULT_RUNS_DIR / _sanitize_run_name(run_name) / "artifacts"
                        if not req.groundability.proceed_allowed:
                            save_blocked_groundability_artifacts(pending_out, req)
                        st.session_state["pending_req"] = req.model_dump()
                        st.session_state["pending_docs_dir"] = docs_path_str
                        st.session_state["pending_out_dir"] = str(pending_out)
                        st.session_state["pending_tokens_used"] = llm.budget.tokens_used
                except Exception as exc:
                    st.error(f"Intake step failed: {exc}")

        if "pending_req" in st.session_state and st.session_state.get("pending_docs_dir") == docs_path_str:
            req_obj = RequirementsDoc.model_validate(st.session_state["pending_req"])
            with st.container(border=True):
                render_card_header(
                    "doc",
                    "Human Checkpoint — Review & Edit Requirements",
                    "Approve or edit clarifying answers, scope, and refusal boundaries before agent generation.",
                )
                if not req_obj.groundability.proceed_allowed:
                    st.error(
                        f"Groundability Guard Blocked Generation ({req_obj.groundability.status}): "
                        f"{req_obj.groundability.summary}"
                    )
                    st.markdown(render_requirements_md(req_obj))
                else:
                    if req_obj.groundability.status == "PARTIAL_FLAGGED":
                        st.warning(f"Partial Groundability Gaps Flagged: {req_obj.groundability.unsupported_topics}")
                    with st.form("human_checkpoint_form"):
                        if req_obj.clarifying_qa:
                            st.markdown("**Intake Clarifying Questions (<= 5):**")
                            edited_qas = []
                            for qi, qa in enumerate(req_obj.clarifying_qa):
                                ans_val = st.text_input(
                                    f"Q{qi + 1}: {qa.question}", value=qa.answer, key=f"qa_edit_{qi}"
                                )
                                edited_qas.append((qa.question, ans_val))
                        else:
                            edited_qas = []
                        edited_scope = st.text_area("Scope", value=req_obj.scope)
                        c_aud, c_tone = st.columns(2)
                        with c_aud:
                            edited_audience = st.text_input("Audience", value=req_obj.audience)
                        with c_tone:
                            edited_tone = st.text_input("Tone", value=req_obj.tone)
                        edited_must_ans = st.text_area(
                            "Must-Answer Topics (one per line)", value="\n".join(req_obj.must_answer_topics)
                        )
                        edited_must_ref = st.text_area(
                            "Must-Refuse Topics (one per line)", value="\n".join(req_obj.must_refuse_topics)
                        )
                        approve_btn = st.form_submit_button("Approve & Generate Tested Agent", type="primary")
                    if approve_btn:
                        if edited_qas:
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
                        prior_tokens = int(st.session_state.get("pending_tokens_used", 0))
                        sb = st.status("Generating, Evaluating & Optimizing Approved Agent...", expanded=True)
                        try:
                            ok_cfg, cfg_err = llm_cfg.validate()
                            if not ok_cfg:
                                raise ValueError(cfg_err)
                            budget = BudgetState(
                                max_tokens=budget_cfg.max_tokens,
                                max_seconds=budget_cfg.max_seconds,
                                tokens_used=prior_tokens,
                            )
                            llm = LLMClient(config=llm_cfg, budget=budget)
                            llm.reset_timer()
                            inv, loaded_docs = inspect_and_load_corpus(docs_p)
                            res = run_factory_from_requirements(
                                requirements=req_obj,
                                inventory=inv,
                                loaded_docs=loaded_docs,
                                output_dir=out_dir,
                                llm=llm,
                                budget_config=budget_cfg,
                                use_llm_judge=use_llm_judge,
                                progress_cb=lambda m: sb.write(m),
                            )
                            st.session_state["active_artifact_dir"] = str(out_dir)
                            delivered_sc = compute_scorecard(0, "delivered", res.final_verdicts)
                            sb.update(label="Approved Agent Built", state="complete")
                            st.success(f"Built & verified. Pass rate: {delivered_sc.overall_pass_rate:.1%}")
                        except Exception as exc:
                            sb.update(label="Build Failed", state="error")
                            st.error(f"Error: {exc}")


def _render_chat_runner_tab(llm_cfg: LLMConfig) -> None:
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No built agents found yet. Build one in Factory Builder or run a demo first.")
        return

    default_idx = 0
    active_str = st.session_state.get("active_artifact_dir")
    if active_str:
        for i, d in enumerate(art_dirs):
            if str(d) == active_str:
                default_idx = i
                break

    with st.container(border=True):
        render_card_header(
            "chat",
            "Generic Chat Runner",
            "Load any declarative agent_definition.json and test live responses with citations and tool traces.",
        )
        selected_dir = st.selectbox(
            "Select Built Agent Artifacts",
            art_dirs,
            index=default_idx,
            format_func=lambda p: f"{p.parent.name} ({p.name})",
            key="chat_select_agent",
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

        if st.button("Clear Conversation", key="btn_clear_chat"):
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
            try:
                ok_cfg, cfg_err = llm_cfg.validate()
                if not ok_cfg:
                    raise ValueError(cfg_err)
                with st.spinner("Retrieving & generating grounded response..."):
                    llm = LLMClient(config=llm_cfg)
                    runner = AgentRunner.from_definition_file(def_path, llm=llm)
                    hist_plain = [
                        {"role": m["role"], "content": m["content"]} for m in st.session_state[chat_key][:-1]
                    ]
                    resp = runner.run_turn(prompt_q, chat_history=hist_plain)
                st.markdown(resp.answer)
                meta = {
                    "citations": resp.citations,
                    "refused": resp.refused,
                    "contract_compliant": resp.contract_compliant,
                    "latency_seconds": resp.latency_seconds,
                    "tool_calls": resp.tool_calls_made,
                    "retrieved_chunks": [
                        {
                            "source": c["source_file"],
                            "section": c["section_label"],
                            "score": c["score"],
                            "snippet": c["text"][:220],
                        }
                        for c in resp.retrieved_chunks
                    ],
                }
                with st.expander("Evidence, Citations & Tool Trace"):
                    st.json(meta)
                st.session_state[chat_key].append({"role": "assistant", "content": resp.answer, "meta": meta})
            except Exception as exc:
                st.error(f"Chat request failed: {exc}")


def _render_scorecard_report_tab(key_prefix: str = "rep") -> None:
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No completed agent artifacts found yet.")
        return

    default_idx = 0
    active_str = st.session_state.get("active_artifact_dir")
    if active_str:
        for i, d in enumerate(art_dirs):
            if str(d) == active_str:
                default_idx = i
                break

    with st.container(border=True):
        render_card_header(
            "chart",
            "Scorecard & Honest Quality Report",
            "Inspect per-iteration trajectories, failure categories, and remaining edge-case diagnostics.",
        )
        rep_dir = st.selectbox(
            "Select Run to Inspect",
            art_dirs,
            index=default_idx,
            format_func=lambda p: f"{p.parent.name}/{p.name}",
            key=f"{key_prefix}_dir_select",
        )

    sc_path = rep_dir / "scorecard.json"
    verdicts_path = rep_dir / "final_verdicts.json"
    report_path = rep_dir / "final_report.md"

    try:
        if verdicts_path.exists():
            v_raw = json.loads(verdicts_path.read_text(encoding="utf-8"))
            v_models = [JudgeVerdict.model_validate(x) for x in v_raw]
            delivered = compute_scorecard(0, "delivered", v_models)
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Final Pass Rate", f"{delivered.overall_pass_rate:.1%}", f"{delivered.passed_cases}/{delivered.total_cases} passed")
            m2.metric("Mean Composite Score", f"{delivered.mean_score:.3f}")
            m3.metric("Grounding Rate", f"{delivered.grounding_rate:.1%}")
            m4.metric("Refusal Accuracy", f"{delivered.refusal_accuracy:.1%}")
        elif sc_path.exists():
            sc_data = json.loads(sc_path.read_text(encoding="utf-8"))
            if sc_data:
                latest = sc_data[-1]
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Final Pass Rate", f"{latest['overall_pass_rate']:.1%}", f"{latest['passed_cases']}/{latest['total_cases']} passed")
                m2.metric("Mean Composite Score", f"{latest['mean_score']:.3f}")
                m3.metric("Grounding Rate", f"{latest['grounding_rate']:.1%}")
                m4.metric("Refusal Accuracy", f"{latest['refusal_accuracy']:.1%}")

        if sc_path.exists():
            sc_data = json.loads(sc_path.read_text(encoding="utf-8"))
            if sc_data:
                df_sc = pd.DataFrame(sc_data)
                with st.container(border=True):
                    st.subheader("Per-Iteration Improvement Trajectory")
                    chart_cols = ["label", "overall_pass_rate", "mean_score", "grounding_rate", "refusal_accuracy"]
                    if all(c in df_sc.columns for c in chart_cols):
                        st.line_chart(df_sc[chart_cols].set_index("label"))
                    st.dataframe(df_sc, width="stretch")

        if verdicts_path.exists():
            v_data = json.loads(verdicts_path.read_text(encoding="utf-8"))
            if v_data:
                with st.container(border=True):
                    st.subheader("Per-Case Eval Inspector")
                    df_v = pd.DataFrame(
                        [
                            {
                                "Case ID": v["case_id"],
                                "Category": v["category"],
                                "Passed": v["passed"],
                                "Score": v["score"],
                                "Failure Category": v.get("failure_category") or "—",
                                "Question": v["question"],
                                "Explanation": v["explanation"],
                            }
                            for v in v_data
                        ]
                    )
                    st.dataframe(df_v, width="stretch")

        if report_path.exists():
            with st.expander("Full Honest Quality Report (Markdown)", expanded=True):
                st.markdown(report_path.read_text(encoding="utf-8"))
    except Exception as exc:
        st.error(f"Could not parse run artifacts cleanly: {exc}")


def _render_regression_lab_tab(llm_cfg: LLMConfig, use_llm_judge: bool) -> None:
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No built runs available yet.")
        return

    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        with st.container(border=True):
            render_card_header(
                "flask",
                "Factory vs Human Baseline",
                "Compare ForgeAI against a hand-crafted baseline on the same eval suite.",
            )
            baseline_comp_files = (
                list(DEFAULT_DEMOS_DIR.rglob("baseline_comparison.md")) if DEFAULT_DEMOS_DIR.exists() else []
            )
            if baseline_comp_files:
                for bcf in baseline_comp_files:
                    with st.expander(f"Committed Comparison: {bcf.parent.parent.name}", expanded=True):
                        st.markdown(bcf.read_text(encoding="utf-8"))
            target_art = st.selectbox(
                "Run Fresh Baseline Comparison On",
                art_dirs,
                format_func=lambda p: p.parent.name,
                key="base_art",
            )
            human_def_file = st.file_uploader(
                "Upload Human Baseline agent_definition.json", type=["json"], key="hum_up"
            )
            if st.button("Run Head-to-Head Baseline Eval", key="btn_baseline_eval"):
                ok_cfg, cfg_err = llm_cfg.validate()
                if not ok_cfg:
                    st.error(f"Invalid LLM configuration: {cfg_err}")
                elif not human_def_file:
                    st.warning("Please upload a human baseline agent_definition.json file first.")
                elif len(human_def_file.getvalue()) > MAX_UPLOAD_BYTES:
                    st.error("Human baseline JSON exceeds the 25 MB upload limit.")
                else:
                    try:
                        AgentDefinition.model_validate_json(human_def_file.getvalue().decode("utf-8"))
                        tmp_h = target_art / "uploaded_human_baseline.json"
                        tmp_h.write_bytes(human_def_file.getvalue())
                        llm = LLMClient(config=llm_cfg)
                        with st.spinner("Evaluating Factory vs Human Baseline..."):
                            compare_factory_vs_human(target_art, tmp_h, llm=llm, use_llm_judge=use_llm_judge)
                        st.markdown((target_art / "baseline_comparison.md").read_text(encoding="utf-8"))
                    except Exception as exc:
                        st.error(f"Baseline comparison failed: {exc}")

    with col_b:
        with st.container(border=True):
            render_card_header(
                "layers",
                "Regression Mode (Docs Changed)",
                "Re-run saved eval sets after document revisions and pinpoint what broke.",
            )
            committed_reg = (
                list(DEFAULT_DEMOS_DIR.rglob("regression_report.md")) if DEFAULT_DEMOS_DIR.exists() else []
            )
            if committed_reg:
                for cr in committed_reg:
                    with st.expander(f"Committed Regression: {cr.parent.parent.name}", expanded=False):
                        st.markdown(cr.read_text(encoding="utf-8"))

            reg_art = st.selectbox(
                "Select Original Agent Artifacts",
                art_dirs,
                format_func=lambda p: p.parent.name,
                key="reg_art",
            )
            mod_files = st.file_uploader(
                "Upload Updated Document Set",
                type=["pdf", "csv", "txt", "md", "json"],
                accept_multiple_files=True,
                key="reg_files",
            )
            if st.button("Run Regression Suite", key="btn_run_regress"):
                ok_cfg, cfg_err = llm_cfg.validate()
                if not ok_cfg:
                    st.error(f"Invalid LLM configuration: {cfg_err}")
                elif not mod_files:
                    st.warning("Please upload at least one updated document first.")
                else:
                    oversized_reg = [mf.name for mf in mod_files if len(mf.getvalue()) > MAX_UPLOAD_BYTES]
                    if oversized_reg:
                        st.error(f"File(s) exceed the 25 MB limit: {', '.join(oversized_reg)}")
                    else:
                        try:
                            reg_docs_dir = DEFAULT_RUNS_DIR / f"reg_{int(time.time())}" / "docs"
                            reg_docs_dir.mkdir(parents=True, exist_ok=True)
                            for mf in mod_files:
                                (reg_docs_dir / _safe_upload_name(mf.name)).write_bytes(mf.getvalue())
                            llm = LLMClient(config=llm_cfg)
                            with st.spinner("Re-indexing updated corpus & running saved eval set..."):
                                rep = run_regression_check(reg_art, reg_docs_dir, llm=llm, use_llm_judge=use_llm_judge)
                            st.markdown(render_regression_md(rep))
                        except Exception as exc:
                            st.error(f"Regression run failed: {exc}")


def _render_runs_history_view() -> None:
    render_hero_header(
        "Runs & History",
        "Browse built agents across demos and workspace runs, or load one into Chat Runner and Reports.",
        show_illustration=False,
    )
    art_dirs = _discover_artifact_dirs()
    if not art_dirs:
        st.info("No completed runs found yet.")
        return

    rows = []
    for d in art_dirs:
        try:
            agent_def = AgentDefinition.model_validate_json((d / "agent_definition.json").read_text(encoding="utf-8"))
            pass_str = "—"
            score_str = "—"
            vp = d / "final_verdicts.json"
            if vp.exists():
                vs = [JudgeVerdict.model_validate(x) for x in json.loads(vp.read_text(encoding="utf-8"))]
                sc = compute_scorecard(0, "delivered", vs)
                pass_str = f"{sc.overall_pass_rate:.1%} ({sc.passed_cases}/{sc.total_cases})"
                score_str = f"{sc.mean_score:.3f}"
            rows.append(
                {
                    "Run": d.parent.name,
                    "Agent Name": agent_def.name,
                    "Version": f"v{agent_def.version}",
                    "Tools": ", ".join(agent_def.tools) or "None (Pure RAG)",
                    "Pass Rate": pass_str,
                    "Mean Score": score_str,
                    "Path": str(d),
                }
            )
        except Exception as exc:
            rows.append(
                {
                    "Run": d.parent.name,
                    "Agent Name": f"Unreadable ({type(exc).__name__})",
                    "Version": "—",
                    "Tools": "—",
                    "Pass Rate": "—",
                    "Mean Score": "—",
                    "Path": str(d),
                }
            )

    with st.container(border=True):
        st.dataframe(pd.DataFrame(rows), width="stretch")
        picked = st.selectbox(
            "Select Run to Open",
            art_dirs,
            format_func=lambda p: f"{p.parent.name} ({p.name})",
            key="history_pick",
        )
        c1, c2 = st.columns([0.22, 0.78])
        with c1:
            if st.button("Open in Reports", type="primary", key="hist_open_rep"):
                st.session_state["active_artifact_dir"] = str(picked)
                st.session_state["nav_section"] = "Reports"
                st.rerun()


def _render_tools_registry_view() -> None:
    render_hero_header(
        "Tools Registry",
        "Implemented tools available to ForgeAI’s strict Tool Defect Guard. "
        "Agents receive only the tools required by their brief and corpus.",
        show_illustration=False,
    )
    for name, spec in TOOL_REGISTRY.items():
        with st.container(border=True):
            st.markdown(f"#### `{name}`")
            st.markdown(spec.description)
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**When to attach:** {spec.when_to_use}")
                st.markdown(f"**When NOT to attach:** {spec.when_not_to_use}")
            with c2:
                st.markdown("**Parameters Schema:**")
                st.json(spec.parameters_schema)


# ---------------------------------------------------------------------------
# APPLICATION ENTRYPOINT
# ---------------------------------------------------------------------------
llm_cfg, budget_cfg, nav_section = _build_sidebar()
use_llm_judge = bool(st.session_state.get("use_llm_judge", True))

_render_top_bar(llm_cfg)

if nav_section == "Agent Factory":
    render_hero_header(
        "ForgeAI — Autonomous Agent Factory",
        "Turn a brief and your source documents into a grounded agent, "
        "<strong>with verified evaluations</strong> and a quality report.",
        show_illustration=True,
    )

    tab_factory, tab_chat, tab_report, tab_lab = st.tabs(
        [
            "Factory Builder",
            "Generic Chat Runner",
            "Scorecard & Honest Report",
            "Regression & Baseline Lab",
        ]
    )
    with tab_factory:
        _render_factory_builder_tab(llm_cfg, budget_cfg, use_llm_judge)
    with tab_chat:
        _render_chat_runner_tab(llm_cfg)
    with tab_report:
        _render_scorecard_report_tab("tab_rep")
    with tab_lab:
        _render_regression_lab_tab(llm_cfg, use_llm_judge)
elif nav_section == "Runs & History":
    _render_runs_history_view()
elif nav_section == "Reports":
    render_hero_header(
        "Scorecard & Honest Reports",
        "Full audit reports, optimization diffs, and per-case evaluation diagnostics.",
        show_illustration=False,
    )
    _render_scorecard_report_tab("nav_rep")
elif nav_section == "Tools Registry":
    _render_tools_registry_view()
