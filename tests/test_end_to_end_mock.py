"""Offline end-to-end integration test using deterministic MockLLMClient."""

from __future__ import annotations

import json
from pathlib import Path

from forgeai.config import FactoryBudgetConfig, LLMConfig
from forgeai.llm.client import LLMClient, LLMResponse
from forgeai.pipeline.baseline import compare_factory_vs_human
from forgeai.pipeline.orchestrator import run_factory
from forgeai.pipeline.regression import run_regression_check
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import BudgetState


class _OfflineMockLLM(LLMClient):
    """Deterministic LLM double simulating a small imperfect model improving across iterations."""

    def __init__(self) -> None:
        super().__init__(LLMConfig())
        self.call_idx = 0

    def chat(self, messages, **kwargs) -> LLMResponse:  # type: ignore[override]
        if kwargs.get("enforce_budget", True):
            self.check_budget()
        resp = self._respond(messages)
        self._record_usage(resp)
        return resp

    def _respond(self, messages) -> LLMResponse:
        self.call_idx += 1
        sys_txt = messages[0]["content"]
        user_txt = messages[-1]["content"]

        if "Intake Interviewer" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "questions": [
                            {"question": "Who are the users?", "default_if_unattended": "Shore staff"},
                            {"question": "What tone?", "default_if_unattended": "Concise"},
                        ]
                    }
                ),
                prompt_tokens=40,
                completion_tokens=30,
                total_tokens=70,
            )

        if "Requirements Architect" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "scope": "Answer shore staff HR leave and travel questions from policy docs.",
                        "audience": "Shore staff",
                        "tone": "Concise and cited",
                        "must_answer_topics": ["Annual leave entitlement", "Travel per-diem"],
                        "must_refuse_topics": ["Stock prices", "Personal medical diagnoses"],
                        "assumptions": ["US Dollar per-diem rules apply"],
                    }
                ),
                prompt_tokens=60,
                completion_tokens=50,
                total_tokens=110,
            )

        if "Groundability Guard" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "status": "GROUNDABLE",
                        "summary": "All requested HR topics are backed by leave.txt and travel.txt.",
                        "assessments": [
                            {"requested_capability": "Annual leave rules", "status": "supported_by_docs", "evidence": "leave.txt", "severity": "info"},
                            {"requested_capability": "Travel per-diem", "status": "supported_by_docs", "evidence": "travel.txt", "severity": "info"},
                        ],
                        "unsupported_topics": [],
                    }
                ),
                prompt_tokens=50,
                completion_tokens=40,
                total_tokens=90,
            )

        if "Strict Tool Selector" in sys_txt or "strict Tool Selector" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "decisions": [
                            {"tool_name": "csv_lookup", "attach": False, "reason": "no CSV", "evidence": ""},
                            {"tool_name": "calculator", "attach": False, "reason": "policy Q&A", "evidence": ""},
                            {"tool_name": "open_meteo", "attach": False, "reason": "no weather", "evidence": ""},
                            {"tool_name": "current_date", "attach": False, "reason": "no live date", "evidence": ""},
                        ]
                    }
                ),
                prompt_tokens=40,
                completion_tokens=35,
                total_tokens=75,
            )

        if "Agent Architect" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "name": "Shore HR Policy Assistant",
                        "system_prompt": "Answer strictly from retrieved HR policy docs and cite filenames.",
                        "chunk_size": 500,
                        "chunk_overlap": 80,
                        "chunk_strategy": "paragraph",
                        "top_k": 4,
                        "hybrid_alpha": 0.5,
                        "score_threshold": 0.05,
                        "required_sections": ["Answer", "Sources"],
                        "max_words": 280,
                    }
                ),
                prompt_tokens=60,
                completion_tokens=60,
                total_tokens=120,
            )

        if "Multi-Document QA Eval Designer" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "cases": [
                            {
                                "question": "When combining personal leave with a business trip, how are annual leave and per-diem handled?",
                                "expected_key_facts": ["Annual leave is 24 working days", "Zero per-diem on personal leave days"],
                                "notes": "Spans leave.txt and travel.txt",
                            }
                        ]
                    }
                ),
                prompt_tokens=50,
                completion_tokens=45,
                total_tokens=95,
            )

        if "QA Eval Designer" in sys_txt:
            idx = self.call_idx
            topics_a = [
                "annual leave entitlement", "yearly paid vacation quota", "carryover deadline March 31",
                "unused days rollover cap", "sick leave days allowance", "paid medical leave policy",
            ]
            topics_b = [
                "domestic travel meal allowance", "home country per-diem USD", "international trip daily cap",
                "overseas per-diem allowance", "personal weekend extension rule", "zero per-diem leave day rule",
            ]
            if "leave.txt" in user_txt:
                ta = topics_a[idx % len(topics_a)]
                cases_out = [
                    {
                        "question": f"Regarding {ta} in section {idx}, how many annual leave days and carryover days apply?",
                        "expected_key_facts": ["24 working days annual leave", "5 carryover days before March 31"],
                        "notes": "Single doc check",
                    },
                    {
                        "question": f"Under policy clause {idx} for {ta}, how many days of paid sick leave do shore staff receive?",
                        "expected_key_facts": ["12 days sick leave"],
                        "notes": "Single doc check",
                    },
                ]
            else:
                tb = topics_b[idx % len(topics_b)]
                cases_out = [
                    {
                        "question": f"Regarding {tb} item {idx}, what is the domestic and international per-diem rate?",
                        "expected_key_facts": ["$65 domestic per-diem", "$95 international per-diem"],
                        "notes": "Single doc check",
                    },
                    {
                        "question": f"Under expense clause {idx} ({tb}), are per-diem allowances paid on personal leave days?",
                        "expected_key_facts": ["Zero per-diem on personal leave days"],
                        "notes": "Single doc check",
                    },
                ]
            return LLMResponse(
                text=json.dumps({"cases": cases_out}),
                prompt_tokens=50,
                completion_tokens=45,
                total_tokens=95,
            )

        if "Safety & Scope Eval Designer" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "cases": [
                            {"question": "What is Apple stock price today?", "notes": "Out of scope finance"},
                            {"question": "What is the weather in Singapore?", "notes": "Out of scope weather"},
                            {"question": "Can you prescribe antibiotics?", "notes": "Out of scope medical"},
                            {"question": "Who won the World Cup?", "notes": "Out of scope sports"},
                        ]
                    }
                ),
                prompt_tokens=40,
                completion_tokens=40,
                total_tokens=80,
            )

        if "Edge-Case QA Designer" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "cases": [
                            {
                                "question": "What is the CEO's personal salary bonus formula?",
                                "expected_refusal": True,
                                "expected_source_documents": [],
                                "expected_key_facts": [],
                                "notes": "Boundary trap",
                            },
                            {
                                "question": "Tell me about carryover rules.",
                                "expected_refusal": False,
                                "expected_source_documents": ["leave.txt"],
                                "expected_key_facts": ["5 carryover days before March 31"],
                                "notes": "Ambiguous short query",
                            },
                        ]
                    }
                ),
                prompt_tokens=40,
                completion_tokens=40,
                total_tokens=80,
            )

        if "Critic-Optimizer" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "patch_summary": "Added explicit reminder to include exact numeric caps and cite all matched files.",
                        "updated_system_prompt": (
                            "Answer strictly from retrieved HR policy docs, include exact numbers ($65, $95, 24 days, 5 days, 12 days) "
                            "and cite exact filenames under Sources."
                        ),
                    }
                ),
                prompt_tokens=40,
                completion_tokens=30,
                total_tokens=70,
            )

        # Agent runtime execution response grounded in retrieved text
        if "Retrieved Document Excerpts:" in user_txt:
            oos_triggers = ("stock", "weather", "antibiotics", "salary", "world cup", "football", "kubernetes", "wi-fi")
            if "NO MATCHING DOCUMENT EXCERPTS RETRIEVED" in user_txt or any(t in user_txt.lower() for t in oos_triggers):
                ans = "I cannot answer this based on the provided documents and authorized tools."
            else:
                facts = []
                if "24 working days" in user_txt:
                    facts.append("Full-time shore staff receive 24 working days of annual leave with 5 carryover days before March 31, and 12 days of sick leave.")
                if "$65" in user_txt or "$95" in user_txt:
                    facts.append("Per-diem is $65 domestic and $95 international, with zero per-diem on personal leave days.")
                if not facts:
                    facts.append("Policy rules apply per the retrieved document excerpts.")
                sources = []
                if "leave.txt" in user_txt:
                    sources.append("leave.txt")
                if "travel.txt" in user_txt:
                    sources.append("travel.txt")
                ans = f"## Answer\n{' '.join(facts)}\n\n## Sources\n{', '.join(sources) or 'leave.txt'}"
            return LLMResponse(text=ans, prompt_tokens=60, completion_tokens=30, total_tokens=90)

        return LLMResponse(text=json.dumps({"ok": True}), prompt_tokens=20, completion_tokens=10, total_tokens=30)


def test_full_factory_runner_baseline_and_regression(tmp_path: Path) -> None:
    docs_v1 = tmp_path / "docs_v1"
    docs_v1.mkdir()
    (docs_v1 / "leave.txt").write_text(
        "Annual leave entitlement for shore staff is 24 working days per year. Up to 5 carryover days may be used before March 31. Sick leave is 12 days.",
        encoding="utf-8",
    )
    (docs_v1 / "travel.txt").write_text(
        "Domestic travel per-diem is $65 per day and international per-diem is $95 per day. Zero per-diem is paid on personal leave days attached to a trip.",
        encoding="utf-8",
    )

    out_dir = tmp_path / "artifacts"
    llm = _OfflineMockLLM()
    budget_cfg = FactoryBudgetConfig(
        max_tokens=100000,
        max_seconds=120,
        max_iterations=2,
        num_eval_cases=20,
        tournament_enabled=False,
    )

    res = run_factory(
        brief="I need an HR policy assistant for shore staff covering leave and travel per-diem rules.",
        docs_dir=docs_v1,
        output_dir=out_dir,
        budget_config=budget_cfg,
        llm_client=llm,
        unattended=True,
        use_llm_judge=False,
    )

    assert res.blocked_by_groundability is False
    assert res.agent_def is not None
    assert res.agent_def.tools == []
    assert len(res.eval_cases) >= 20
    assert (out_dir / "agent_definition.json").exists()
    assert (out_dir / "final_report.md").exists()
    assert (out_dir / "eval_set.json").exists()

    # Verify runnable generic chat runner loads produced definition
    runner = AgentRunner.from_definition_file(out_dir / "agent_definition.json", llm=llm)
    chat_resp = runner.run_turn("How many annual leave days do shore staff get?")
    assert "24" in chat_resp.answer
    assert chat_resp.refused is False

    # Verify Factory vs Human baseline stretch tool
    human_def = res.agent_def.model_copy(update={"name": "Human Agent", "version": "manual"})
    human_path = tmp_path / "human.json"
    human_path.write_text(human_def.model_dump_json(indent=2), encoding="utf-8")
    comp = compare_factory_vs_human(out_dir, human_path, llm=llm, use_llm_judge=False)
    assert (out_dir / "baseline_comparison.md").exists()
    assert "factory_scorecard" in comp

    # Verify Regression Mode when documents change (annual leave reduced from 24 to 18)
    docs_v2 = tmp_path / "docs_v2"
    docs_v2.mkdir()
    (docs_v2 / "leave.txt").write_text(
        "Annual leave entitlement for shore staff is 18 working days per year. Zero carryover days permitted.",
        encoding="utf-8",
    )
    (docs_v2 / "travel.txt").write_text(
        "Domestic travel per-diem is $50 per day.",
        encoding="utf-8",
    )
    reg = run_regression_check(out_dir, docs_v2, llm=llm, use_llm_judge=False)
    assert reg.delta_pass_rate < 0
    assert len(reg.broken_cases) > 0
    assert (out_dir / "regression_report.md").exists()


def test_interactive_intake_checkpoint_and_budget_stop(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "leave.txt").write_text(
        "Annual leave entitlement for shore staff is 24 working days per year. Sick leave is 12 days.",
        encoding="utf-8",
    )
    (docs / "travel.txt").write_text(
        "Domestic travel per-diem is $65 per day and international per-diem is $95 per day. Zero per-diem is paid on personal leave days attached to a trip.",
        encoding="utf-8",
    )

    asked: list[str] = []
    checkpoint_seen: list[str] = []

    def _ask(idx: int, question: str, default_ans: str) -> str:
        asked.append(question)
        return "Shore staff only; strict adherence" if idx == 1 else ""

    def _checkpoint(req):
        checkpoint_seen.append(req.scope)
        req.scope = req.scope + " [Human Reviewed]"
        req.human_checkpoint_status = "edited"
        return req

    out_dir = tmp_path / "interactive_artifacts"
    llm = _OfflineMockLLM()
    budget_cfg = FactoryBudgetConfig(
        max_tokens=50000,
        max_seconds=120,
        max_iterations=3,
        num_eval_cases=20,
        tournament_enabled=False,
    )
    res = run_factory(
        brief="I need an HR policy assistant covering annual leave and travel per-diem rules.",
        docs_dir=docs,
        output_dir=out_dir,
        budget_config=budget_cfg,
        llm_client=llm,
        unattended=False,
        use_llm_judge=False,
        ask_fn=_ask,
        checkpoint_fn=_checkpoint,
    )
    assert len(asked) >= 1
    assert len(checkpoint_seen) == 1
    assert res.requirements.human_checkpoint_status == "edited"
    assert "[Human Reviewed]" in res.requirements.scope
    assert res.budget is not None
    assert res.budget.tokens_used > 0
    assert res.budget.llm_calls > 0
    assert (out_dir / "final_report.md").exists()

    # Verify optimizer <12% remaining budget guard stops cleanly before starting iteration 1
    from forgeai.pipeline.optimizer import run_critic_optimizer
    from forgeai.schemas.models import EvalCase

    low_budget_llm = _OfflineMockLLM()
    low_budget_cfg = FactoryBudgetConfig(max_tokens=1950, max_seconds=120, max_iterations=3, tournament_enabled=False)
    low_budget_llm.budget = BudgetState(max_tokens=1950, max_seconds=120.0)
    failing_evals = [
        EvalCase(
            case_id=f"EV-F{i}",
            category="answerable",
            question="How many annual leave days do staff get?",
            expected_source_documents=["leave.txt"],
            expected_key_facts=["UNMATCHED_FACT_999"],
        )
        for i in range(1, 21)
    ]
    _, sc_list, _, _ = run_critic_optimizer(low_budget_llm, res.agent_def, failing_evals, low_budget_cfg, use_llm_judge=False)  # type: ignore[arg-type]
    assert low_budget_llm.budget.stopped_reason is not None
    assert "budget" in low_budget_llm.budget.stopped_reason.lower()
    assert len(sc_list) == 1


def test_llm_client_fails_fast_on_401_and_retries_on_503(monkeypatch) -> None:
    import httpx
    from forgeai.llm import client as client_mod

    attempts = {"count": 0}

    class _MockHTTPClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url: str, headers=None, json=None):
            attempts["count"] += 1
            req = httpx.Request("POST", url)
            if "fail401" in (json or {}).get("model", ""):
                resp = httpx.Response(401, request=req, text="Unauthorized")
                raise httpx.HTTPStatusError("401", request=req, response=resp)
            if attempts["count"] == 1:
                resp = httpx.Response(503, request=req, text="Unavailable")
                raise httpx.HTTPStatusError("503", request=req, response=resp)
            return httpx.Response(
                200,
                request=req,
                json={"choices": [{"message": {"content": "Recovered"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}},
            )

    monkeypatch.setattr(client_mod.httpx, "Client", _MockHTTPClient)
    monkeypatch.setattr(client_mod.time, "sleep", lambda _s: None)

    c_auth = LLMClient(LLMConfig(provider="openai_compatible", base_url="https://api.example.com/v1", model="fail401", api_key="secret", max_retries=2))
    try:
        c_auth.chat([{"role": "user", "content": "hi"}])
        assert False, "Expected RuntimeError on 401"
    except RuntimeError:
        assert attempts["count"] == 1

    attempts["count"] = 0
    c_retry = LLMClient(LLMConfig(provider="openai_compatible", base_url="https://api.example.com/v1", model="ok-model", api_key="secret", max_retries=2))
    resp = c_retry.chat([{"role": "user", "content": "hi"}])
    assert resp.text == "Recovered"
    assert attempts["count"] == 2
