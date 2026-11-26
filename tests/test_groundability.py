"""Tests for Groundability Guard blocking unsupported briefs & flagging partial gaps."""

from __future__ import annotations

import json
from pathlib import Path

from forgeai.config import LLMConfig
from forgeai.ingestion.loader import inspect_and_load_corpus
from forgeai.llm.client import LLMClient, LLMResponse
from forgeai.pipeline.intake import evaluate_groundability, run_intake


class _MockGroundabilityLLM(LLMClient):
    def __init__(self, payload: dict) -> None:
        super().__init__(LLMConfig())
        self.payload = payload

    def chat(self, messages, **kwargs) -> LLMResponse:  # type: ignore[override]
        sys_txt = messages[0]["content"]
        if "Intake Interviewer" in sys_txt:
            return LLMResponse(text=json.dumps({"questions": [{"question": "Tone?", "default_if_unattended": "Formal"}]}))
        if "Requirements Architect" in sys_txt:
            return LLMResponse(
                text=json.dumps(
                    {
                        "scope": "Test scope",
                        "audience": "Staff",
                        "tone": "Formal",
                        "must_answer_topics": ["Topic A"],
                        "must_refuse_topics": [],
                        "assumptions": [],
                    }
                )
            )
        return LLMResponse(text=json.dumps(self.payload))


def test_groundability_blocks_completely_unsupported_brief(tmp_path: Path) -> None:
    (tmp_path / "plants.txt").write_text(
        "Water office peace lilies twice a week with 150ml filtered water.", encoding="utf-8"
    )
    inv, docs = inspect_and_load_corpus(tmp_path)
    llm = _MockGroundabilityLLM(
        {
            "status": "UNGROUNDABLE",
            "summary": "Documents only cover office plant care, not corporate tax or stock trading.",
            "assessments": [
                {"requested_capability": "IRS Form 1120 tax filing", "status": "unsupported", "evidence": "No tax docs", "severity": "critical"},
                {"requested_capability": "NASDAQ stock trading", "status": "unsupported", "evidence": "No trading docs", "severity": "critical"},
            ],
            "unsupported_topics": ["IRS Form 1120 tax filing", "NASDAQ stock trading"],
        }
    )
    req = run_intake(
        llm=llm,
        brief="Build a corporate IRS tax advisor and live NASDAQ stock predictor.",
        inventory=inv,
        loaded_docs=docs,
        unattended=True,
    )
    assert req.groundability.status == "UNGROUNDABLE"
    assert req.groundability.proceed_allowed is False
    assert len(req.groundability.unsupported_topics) == 2


def test_groundability_flags_partial_gap_and_moves_to_must_refuse(tmp_path: Path) -> None:
    (tmp_path / "leave.txt").write_text(
        "Annual leave is 24 working days per year. Sick leave is 12 days.", encoding="utf-8"
    )
    inv, docs = inspect_and_load_corpus(tmp_path)
    llm = _MockGroundabilityLLM(
        {
            "status": "PARTIAL_FLAGGED",
            "summary": "Leave policy is covered, but office cafeteria menu is absent.",
            "assessments": [
                {"requested_capability": "Annual and sick leave rules", "status": "supported_by_docs", "evidence": "leave.txt", "severity": "info"},
                {"requested_capability": "Daily cafeteria lunch menu", "status": "unsupported", "evidence": "No menu doc", "severity": "partial"},
            ],
            "unsupported_topics": ["Daily cafeteria lunch menu"],
        }
    )
    req = run_intake(
        llm=llm,
        brief="Answer annual leave rules and daily cafeteria lunch menu.",
        inventory=inv,
        loaded_docs=docs,
        unattended=True,
    )
    assert req.groundability.status == "PARTIAL_FLAGGED"
    assert req.groundability.proceed_allowed is True
    assert any("cafeteria" in m.lower() for m in req.must_refuse_topics)

    # With strict_groundability=True, even partial gaps block generation
    strict_report = evaluate_groundability(
        llm=llm,
        brief="Answer annual leave rules and daily cafeteria lunch menu.",
        requirements_draft={},
        inventory=inv,
        loaded_docs=docs,
        strict_groundability=True,
    )
    assert strict_report.proceed_allowed is False
