"""Tests for Hardened Judge anti-bias checks and Critic-Optimizer failure classification."""

from __future__ import annotations

import json

from forgeai.config import LLMConfig
from forgeai.llm.client import LLMClient, LLMResponse
from forgeai.pipeline.judge import evaluate_single_case, pairwise_compare_position_swapped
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
