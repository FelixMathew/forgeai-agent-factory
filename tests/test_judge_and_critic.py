"""Tests for Hardened Judge anti-bias checks and Critic-Optimizer failure classification."""

from __future__ import annotations

import json

from pathlib import Path

from forgeai.config import LLMConfig
from forgeai.llm.client import LLMClient, LLMResponse
from forgeai.pipeline.judge import evaluate_single_case, pairwise_compare_position_swapped
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.models import AgentDefinition, AgentResponse, EvalCase


class _PositionBiasedMockJudge(LLMClient):
    """Always votes FIRST in pairwise mode to verify position-swap catches inconsistency."""

    def __init__(self) -> None:
        super().__init__(LLMConfig())

    def chat(self, messages, **kwargs) -> LLMResponse:  # type: ignore[override]
        return LLMResponse(text=json.dumps({"winner": "FIRST", "reason": "biased first position"}))


def _sample_agent() -> AgentDefinition:
    return AgentDefinition(agent_id="test-ag", name="Test Agent", brief="HR", system_prompt="Be concise.")


def test_judge_catches_hallucinated_numbers_and_fake_citations() -> None:
    llm = LLMClient(LLMConfig())
    case = EvalCase(
        case_id="EV-01",
        category="answerable",
        question="How many days of annual leave?",
        expected_refusal=False,
        expected_source_documents=["leave.pdf"],
        expected_key_facts=["24 working days annual leave"],
    )
    bad_resp = AgentResponse(
        answer="## Answer\nStaff get 45 working days and a $9,999 bonus.\n\n## Sources\nfake_policy.pdf",
        citations=["fake_policy.pdf"],
        refused=False,
        retrieved_chunks=[{"source_file": "leave.pdf", "text": "Staff accrue 24 working days per year."}],
        contract_compliant=True,
    )
    verdict = evaluate_single_case(llm, case, bad_resp, _sample_agent(), use_llm_judge=False)
    assert verdict.passed is False
    assert verdict.grounded is False
    assert verdict.failure_category == "hallucination"


def test_judge_distinguishes_retrieval_miss_from_prompt_defect() -> None:
    llm = LLMClient(LLMConfig())
    case = EvalCase(
        case_id="EV-02",
        category="answerable",
        question="What is the hotel cap in Tier-1 cities?",
        expected_refusal=False,
        expected_source_documents=["travel.pdf"],
        expected_key_facts=["$180 per night in Tier-1 cities"],
    )
    # Retrieval miss: retrieved chunks didn't contain travel.pdf or $180
    miss_resp = AgentResponse(
        answer="I cannot answer this based on the provided documents and authorized tools.",
        citations=[],
        refused=True,
        retrieved_chunks=[{"source_file": "conduct.pdf", "text": "MFA is mandatory."}],
    )
    v_miss = evaluate_single_case(llm, case, miss_resp, _sample_agent(), use_llm_judge=False)
    assert v_miss.failure_category == "retrieval_miss"

    # Prompt defect: retrieval DID return travel.pdf with $180, yet agent failed to answer with the fact
    defect_resp = AgentResponse(
        answer="## Answer\nTravel expenses must follow company guidelines.\n\n## Sources\ntravel.pdf",
        citations=["travel.pdf"],
        refused=False,
        retrieved_chunks=[{"source_file": "travel.pdf", "text": "Hotel cap is $180 per night in Tier-1 cities."}],
    )
    v_defect = evaluate_single_case(llm, case, defect_resp, _sample_agent(), use_llm_judge=False)
    assert v_defect.failure_category == "prompt_defect"


def test_pairwise_position_swap_neutralizes_position_bias() -> None:
    llm = _PositionBiasedMockJudge()
    case = EvalCase(case_id="EV-03", category="answerable", question="Q?", expected_key_facts=["fact"])
    pw = pairwise_compare_position_swapped(llm, case, "Answer A", "Answer B")
    assert pw["consistent"] is False
    assert pw["winner"] == "TIE"


def test_judge_allows_cited_filename_digits_and_page_numbers() -> None:
    llm = LLMClient(LLMConfig())
    case = EvalCase(
        case_id="EV-04",
        category="answerable",
        question="What is the maximum daily allowance?",
        expected_refusal=False,
        expected_source_documents=["bc68f4d5-8264-48b2-af89-07c692289f40.pdf"],
        expected_key_facts=["$65 domestic allowance"],
    )
    resp = AgentResponse(
        answer="## Answer\nThe domestic allowance is $65 per day.\n\n## Sources\nbc68f4d5-8264-48b2-af89-07c692289f40.pdf | Section: Page 12",
        citations=["bc68f4d5-8264-48b2-af89-07c692289f40.pdf"],
        refused=False,
        retrieved_chunks=[
            {
                "source_file": "bc68f4d5-8264-48b2-af89-07c692289f40.pdf",
                "section_label": "Page 12",
                "text": "The domestic allowance is $65 per day.",
            }
        ],
        contract_compliant=True,
    )
    verdict = evaluate_single_case(llm, case, resp, _sample_agent(), use_llm_judge=False)
    assert verdict.grounded is True
    assert verdict.deterministic_checks["novel_numbers"] == []
    assert verdict.passed is True


def test_agent_runner_synthesizes_when_tool_steps_exhausted(tmp_path: Path) -> None:
    (tmp_path / "policy.txt").write_text("Shipping fee is $50 plus quantity.", encoding="utf-8")

    class _LoopingToolLLM(LLMClient):
        def __init__(self) -> None:
            super().__init__(LLMConfig())
            self.calls = 0

        def chat(self, messages, **kwargs) -> LLMResponse:  # type: ignore[override]
            self.calls += 1
            if "Tool budget reached" in messages[-1]["content"]:
                return LLMResponse(text="## Answer\nComputed fee is 52.\n\n## Sources\npolicy.txt (calculator)")
            return LLMResponse(text='TOOL_CALL: {"name": "calculator", "arguments": {"expression": "50 + 2"}}')

    agent_def = AgentDefinition(
        agent_id="tool-loop-test",
        name="Tool Loop Agent",
        brief="Calculate shipping fees",
        system_prompt="Use calculator when needed.",
        tools=["calculator"],
        max_tool_steps=2,
        docs_dir=str(tmp_path),
    )
    runner = AgentRunner(agent_def=agent_def, llm=_LoopingToolLLM(), docs_dir=tmp_path)
    resp = runner.run_turn("What is the shipping fee for quantity 2?")
    assert not resp.answer.startswith("TOOL_CALL:")
    assert "52" in resp.answer
    assert len(resp.tool_calls_made) == 2
