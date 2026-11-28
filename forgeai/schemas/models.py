"""Pydantic v2 data contracts for every ForgeAI pipeline stage."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class DocumentMeta(BaseModel):
    filename: str
    relative_path: str
    extension: str
    size_bytes: int
    char_count: int = 0
    page_count: Optional[int] = None
    row_count: Optional[int] = None
    columns: list[str] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    preview_text: str = ""


class CorpusInventory(BaseModel):
    docs_dir: str
    total_files: int
    total_chars: int
    documents: list[DocumentMeta] = Field(default_factory=list)
    file_types: dict[str, int] = Field(default_factory=dict)
    csv_schemas: dict[str, list[str]] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class ClarifyingQA(BaseModel):
    question: str
    answer: str
    source: Literal["user", "auto_inferred"] = "user"


class GroundabilityAssessment(BaseModel):
    requested_capability: str
    status: Literal["supported_by_docs", "supported_by_tool", "unsupported"]
    evidence: str = ""
    severity: Literal["critical", "partial", "info"] = "info"


class GroundabilityReport(BaseModel):
    status: Literal["GROUNDABLE", "PARTIAL_FLAGGED", "UNGROUNDABLE"]
    summary: str
    assessments: list[GroundabilityAssessment] = Field(default_factory=list)
    unsupported_topics: list[str] = Field(default_factory=list)
    supported_ratio: float = 1.0
    proceed_allowed: bool = True


class RequirementsDoc(BaseModel):
    brief: str
    scope: str
    audience: str
    tone: str
    must_answer_topics: list[str] = Field(default_factory=list)
    must_refuse_topics: list[str] = Field(default_factory=list)
    clarifying_qa: list[ClarifyingQA] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    groundability: GroundabilityReport
    human_checkpoint_status: Literal[
        "approved", "edited", "auto_approved_unattended", "rejected"
    ] = "auto_approved_unattended"


class ToolJustification(BaseModel):
    tool_name: str
    attached: bool
    reason: str
    evidence_from_brief_or_docs: str = ""


class RetrievalConfig(BaseModel):
    chunk_size: int = 650
    chunk_overlap: int = 120
    chunk_strategy: Literal["paragraph", "sentence", "fixed_chars"] = "paragraph"
    top_k: int = 5
    hybrid_alpha: float = 0.50  # 1.0 = pure TF-IDF cosine, 0.0 = pure BM25
    score_threshold: float = 0.06
    query_expansion: bool = False
    csv_row_group_size: int = 10


class OutputContract(BaseModel):
    format: Literal["structured_markdown", "json"] = "structured_markdown"
    require_citations: bool = True
    require_explicit_refusal: bool = True
    refusal_phrase: str = "I cannot answer this based on the provided documents and authorized tools."
    required_sections: list[str] = Field(default_factory=lambda: ["Answer", "Sources"])
    max_words: int = 350
    forbidden_behaviors: list[str] = Field(
        default_factory=lambda: [
            "Inventing facts, numbers, dates, or policy rules not present in retrieved context or tool output.",
            "Citing filenames that were not returned by retrieval.",
            "Answering out-of-scope or ungrounded requests instead of refusing clearly.",
        ]
    )


class AgentDefinition(BaseModel):
    agent_id: str
    name: str
    version: str = "0.1.0"
    brief: str
    system_prompt: str
    retrieval_config: RetrievalConfig = Field(default_factory=RetrievalConfig)
    tools: list[str] = Field(default_factory=list)
    tool_audit: list[ToolJustification] = Field(default_factory=list)
    output_contract: OutputContract = Field(default_factory=OutputContract)
    temperature: float = 0.1
    max_tool_steps: int = 4
    docs_dir: str = ""
    prompt_strategy_name: str = "default"


class EvalCase(BaseModel):
    case_id: str
    category: Literal["answerable", "multi_doc", "out_of_scope", "edge_case"]
    question: str
    expected_refusal: bool = False
    expected_source_documents: list[str] = Field(default_factory=list)
    expected_key_facts: list[str] = Field(default_factory=list)
    expected_tools: list[str] = Field(default_factory=list)
    notes: str = ""
    verified_against_source: bool = True


class AgentResponse(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list)
    refused: bool = False
    retrieved_chunks: list[dict[str, Any]] = Field(default_factory=list)
    tool_calls_made: list[dict[str, Any]] = Field(default_factory=list)
    contract_compliant: bool = True
    contract_violations: list[str] = Field(default_factory=list)
    latency_seconds: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0


class JudgeVerdict(BaseModel):
    case_id: str
    category: str
    question: str
    passed: bool
    score: float
    grounded: bool
    fact_coverage: float
    refusal_correct: bool
    contract_compliant: bool
    failure_category: Optional[
        Literal["retrieval_miss", "prompt_defect", "hallucination", "wrong_refusal"]
    ] = None
    deterministic_checks: dict[str, Any] = Field(default_factory=dict)
    llm_checks: dict[str, Any] = Field(default_factory=dict)
    explanation: str = ""
    agent_answer: str = ""
    retrieved_sources: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    latency_seconds: float = 0.0
    tokens_used: int = 0


class IterationScorecard(BaseModel):
    iteration: int
    label: str
    total_cases: int
    passed_cases: int
    overall_pass_rate: float
    mean_score: float
    grounding_rate: float
    refusal_accuracy: float
    contract_compliance_rate: float
    category_pass_rates: dict[str, float] = Field(default_factory=dict)
    failure_counts: dict[str, int] = Field(default_factory=dict)
    mean_latency_s: float = 0.0
    tokens_used: int = 0


class OptimizationChange(BaseModel):
    iteration: int
    target_category: str
    failures_addressed: list[str] = Field(default_factory=list)
    what_changed: str
    config_diff: dict[str, Any] = Field(default_factory=dict)
    why: str
    score_before: float
    score_after: float
    pass_rate_before: float
    pass_rate_after: float
    status: Literal["applied_kept", "rolled_back", "stopped_early"] = "applied_kept"


class TournamentCandidateResult(BaseModel):
    strategy_name: str
    system_prompt: str
    pass_rate: float
    mean_score: float
    pairwise_wins: int = 0
    pairwise_ties: int = 0
    position_consistent_rate: float = 1.0


class BudgetState(BaseModel):
    max_tokens: int
    max_seconds: float
    tokens_used: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    elapsed_seconds: float = 0.0
    llm_calls: int = 0
    stopped_reason: Optional[str] = None


class RegressionCaseDiff(BaseModel):
    case_id: str
    category: str
    question: str
    before_passed: bool
    after_passed: bool
    before_score: float
    after_score: float
    change_type: Literal["regression_broken", "fixed", "unchanged_pass", "unchanged_fail"]
    before_failure: Optional[str] = None
    after_failure: Optional[str] = None
    explanation: str = ""


class RegressionReport(BaseModel):
    baseline_pass_rate: float
    after_pass_rate: float
    delta_pass_rate: float
    broken_cases: list[RegressionCaseDiff] = Field(default_factory=list)
    fixed_cases: list[RegressionCaseDiff] = Field(default_factory=list)
    unchanged_fail_cases: list[RegressionCaseDiff] = Field(default_factory=list)
    unchanged_pass_count: int = 0
    summary: str = ""
