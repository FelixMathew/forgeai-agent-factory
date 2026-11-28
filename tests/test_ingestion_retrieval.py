"""Tests for document ingestion, CSV/PDF chunking, and non-inflating hybrid retrieval."""

from __future__ import annotations

from pathlib import Path

from forgeai.ingestion.loader import inspect_and_load_corpus
from forgeai.ingestion.retriever import HybridRetriever
from forgeai.schemas.models import RetrievalConfig


def test_ingestion_and_hybrid_retrieval(tmp_path: Path) -> None:
    (tmp_path / "leave.txt").write_text(
        "Annual leave entitlement is 24 working days per year. Maximum carryover is 5 days until March 31.",
        encoding="utf-8",
    )
    (tmp_path / "parts.csv").write_text(
        "part_id,part_name,unit_price_usd\n"
        "SP-101,Fuel Injector Nozzle,1450\n"
        "SP-201,Ballast UV Lamp,620\n",
        encoding="utf-8",
    )

    inv, docs = inspect_and_load_corpus(tmp_path)
    assert inv.total_files == 2
    assert "parts.csv" in inv.csv_schemas

    retriever = HybridRetriever.from_documents(docs, RetrievalConfig(top_k=3, score_threshold=0.06))
    hits = retriever.retrieve("What is the unit price of SP-101?")
    assert hits
    assert hits[0].chunk.source_file == "parts.csv"
    assert "1450" in hits[0].chunk.text

    # Out-of-scope query should score near zero and be filtered by score_threshold
    oos_hits = retriever.retrieve("Quantum entanglement superconducting qubits")
    assert oos_hits == []


def test_corrupt_pdf_empty_csv_and_latin1_csv_handled_gracefully(tmp_path: Path) -> None:
    (tmp_path / "corrupt.pdf").write_bytes(b"%PDF-1.4\ncorrupted bytes")
    (tmp_path / "empty.csv").write_bytes(b"")
    (tmp_path / "latin1.csv").write_bytes("part,city\nSP-1,M\xfcnchen\n".encode("latin-1"))
    (tmp_path / "leave.txt").write_text("Annual leave is 24 working days per year.", encoding="utf-8")

    inv, docs = inspect_and_load_corpus(tmp_path)
    loaded_names = {d.meta.filename for d in docs}
    assert "leave.txt" in loaded_names
    assert "latin1.csv" in loaded_names
    assert "corrupt.pdf" not in loaded_names
    assert any("corrupt.pdf" in w for w in inv.warnings)
    assert any("empty.csv" in w for w in inv.warnings)


def test_eval_generator_enforces_minimum_case_count_on_tiny_corpus(tmp_path: Path) -> None:
    from forgeai.config import LLMConfig
    from forgeai.llm.client import LLMClient, LLMResponse
    from forgeai.pipeline.eval_generator import generate_eval_set
    from forgeai.schemas.models import AgentDefinition, GroundabilityReport, RequirementsDoc

    (tmp_path / "leave.txt").write_text(
        "Shore staff accrue 24 annual leave days per year and may carry over 5 days until March 31.",
        encoding="utf-8",
    )
    inv, docs = inspect_and_load_corpus(tmp_path)

    class _SparseEvalLLM(LLMClient):
        def __init__(self) -> None:
            super().__init__(LLMConfig())

        def chat(self, messages, **kwargs) -> LLMResponse:  # type: ignore[override]
            return LLMResponse(text='{"cases": [{"question": "How many annual leave days apply?", "expected_key_facts": ["24 annual leave days"]}]}')

    req = RequirementsDoc(
        brief="Answer HR leave rules.",
        scope="Leave policy",
        audience="Shore staff",
        tone="Concise",
        groundability=GroundabilityReport(status="GROUNDABLE", summary="ok"),
    )
    agent_def = AgentDefinition(agent_id="min-ev", name="MinEval", brief="Leave", system_prompt="Cite leave.txt")
    cases = generate_eval_set(_SparseEvalLLM(), req, agent_def, inv, docs, total_cases=22)
    assert len(cases) == 22
    assert len({c.case_id for c in cases}) == 22
