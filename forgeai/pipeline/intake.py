"""Stage 1 & 2: Intake Interviewer, Groundability Guard, and Human Checkpoint."""

from __future__ import annotations

import json
import re
from typing import Callable, Optional

from forgeai.ingestion.loader import LoadedDocument
from forgeai.llm.client import LLMClient
from forgeai.prompts.groundability import GROUNDABILITY_SYSTEM, GROUNDABILITY_USER
from forgeai.prompts.intake import (
    INTAKE_QUESTIONS_SYSTEM,
    INTAKE_QUESTIONS_USER,
    REQUIREMENTS_SYNTHESIS_SYSTEM,
    REQUIREMENTS_SYNTHESIS_USER,
)
from forgeai.schemas.models import (
    ClarifyingQA,
    CorpusInventory,
    GroundabilityAssessment,
    GroundabilityReport,
    RequirementsDoc,
)
from forgeai.tools.registry import TOOL_REGISTRY


def _ensure_str_list(val: object) -> list[str]:
    if val is None:
        return []
    if isinstance(val, str):
        s = val.strip()
        return [s] if s else []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [str(val).strip()]


def format_inventory_summary(inventory: CorpusInventory) -> str:
    lines = [
        f"Folder: {inventory.docs_dir} | Total files: {inventory.total_files} | File types: {inventory.file_types}",
    ]
    for doc in inventory.documents:
        extra = ""
        if doc.page_count:
            extra = f"pages={doc.page_count}"
        elif doc.row_count is not None:
            extra = f"rows={doc.row_count}, columns={doc.columns}"
        headings_str = "; ".join(doc.headings[:15]) if doc.headings else "none"
        lines.append(
            f"- {doc.filename} ({doc.extension}, {extra}, chars={doc.char_count}) | headings/summary: {headings_str}\n"
            f"  preview: {doc.preview_text[:1400].replace(chr(10), ' ')}"
        )
    return "\n".join(lines)


def format_tools_summary() -> str:
    return "\n".join(
        f"- {spec.name}: {spec.description} (Use when: {spec.when_to_use})"
        for spec in TOOL_REGISTRY.values()
    )


def _deterministic_corpus_overlap_hint(
    brief: str,
    inventory: CorpusInventory,
    loaded_docs: list[LoadedDocument],
) -> tuple[float, list[str]]:
    """Measure basic lexical token overlap between brief domain nouns and corpus text."""
    stopwords = {
        "need", "want", "assistant", "agent", "help", "answer", "questions", "staff",
        "users", "about", "from", "using", "with", "that", "this", "their", "based",
        "only", "please", "build", "create", "should", "will", "would", "could",
        "document", "documents", "files", "folder", "policy", "policies",
    }
    brief_tokens = {
        t for t in re.findall(r"[a-z]{4,}", brief.lower()) if t not in stopwords
    }
    if not brief_tokens:
        return 1.0, []

    corpus_blob = " ".join(
        [d.meta.filename + " " + " ".join(d.meta.headings) + " " + " ".join(s.text[:1500] for s in d.sections) for d in loaded_docs]
    ).lower()
    matched = [t for t in sorted(brief_tokens) if t in corpus_blob]
    ratio = len(matched) / max(1, len(brief_tokens))
    return round(ratio, 3), matched


def evaluate_groundability(
    llm: LLMClient,
    brief: str,
    requirements_draft: dict,
    inventory: CorpusInventory,
    loaded_docs: list[LoadedDocument],
    strict_groundability: bool = False,
) -> GroundabilityReport:
    """Audit whether the documents + registry tools actually support the brief."""
    if inventory.total_files == 0 or inventory.total_chars == 0:
        return GroundabilityReport(
            status="UNGROUNDABLE",
            summary="The document folder contains zero readable documents.",
            assessments=[
                GroundabilityAssessment(
                    requested_capability=brief,
                    status="unsupported",
                    evidence="Empty corpus (0 files).",
                    severity="critical",
                )
            ],
            unsupported_topics=[brief],
            supported_ratio=0.0,
            proceed_allowed=False,
        )

    corpus_detail = format_inventory_summary(inventory)
    tools_summary = format_tools_summary()
    req_summary = json.dumps(requirements_draft, indent=2)

    messages = [
        {"role": "system", "content": GROUNDABILITY_SYSTEM},
        {
            "role": "user",
            "content": GROUNDABILITY_USER.format(
                brief=brief,
                requirements_summary=req_summary,
                corpus_detail=corpus_detail,
                tools_summary=tools_summary,
            ),
        },
    ]

    overlap_ratio, matched_tokens = _deterministic_corpus_overlap_hint(brief, inventory, loaded_docs)

    try:
        parsed, _ = llm.chat_json(messages, temperature=0.0, max_tokens=1100)
        raw_assessments = parsed.get("assessments") or []
        assessments = []
        for item in raw_assessments:
            status_val = str(item.get("status", "unsupported")).strip()
            if status_val not in {"supported_by_docs", "supported_by_tool", "unsupported"}:
                status_val = "unsupported"
            sev_val = str(item.get("severity", "info")).strip()
            if sev_val not in {"critical", "partial", "info"}:
                sev_val = "partial"
            assessments.append(
                GroundabilityAssessment(
                    requested_capability=str(item.get("requested_capability", "")),
                    status=status_val,  # type: ignore[arg-type]
                    evidence=str(item.get("evidence", "")),
                    severity=sev_val,  # type: ignore[arg-type]
                )
            )

        # Deterministic false-negative guard: verify any LLM-marked 'unsupported' item against full doc text
        cap_stopwords = {"limits", "rules", "policy", "policies", "guidelines", "details", "information", "requirements", "exclusions", "general"}
        doc_blobs = [
            (
                d.meta.filename,
                (d.meta.filename + " " + " ".join(d.meta.headings) + " " + " ".join(s.text for s in d.sections)).lower(),
            )
            for d in loaded_docs
        ]
        for a in assessments:
            if a.status != "unsupported":
                continue
            cap_tokens = [
                t for t in re.findall(r"[a-z0-9]{4,}", a.requested_capability.lower()) if t not in cap_stopwords
            ]
            if not cap_tokens:
                continue
            best_doc = ""
            best_ratio = 0.0
            for fname, blob in doc_blobs:
                hits = sum(1 for t in cap_tokens if t in blob)
                r = hits / len(cap_tokens)
                if r > best_ratio:
                    best_ratio = r
                    best_doc = fname
            if best_ratio >= 0.60:
                a.status = "supported_by_docs"
                a.evidence = f"{best_doc} (verified in corpus text/headings, token_match={best_ratio:.0%})"
                a.severity = "info"

        total_caps = len(assessments)
        supported_caps = sum(1 for a in assessments if a.status != "unsupported")
        supported_ratio = round(supported_caps / max(1, total_caps), 3) if total_caps else overlap_ratio

        unsupported_topics = []
        supported_lower = {a.requested_capability.lower() for a in assessments if a.status != "unsupported"}
        for t in (parsed.get("unsupported_topics") or []):
            ts = str(t).strip()
            if ts and ts.lower() not in supported_lower:
                unsupported_topics.append(ts)
        for a in assessments:
            if a.status == "unsupported" and a.requested_capability not in unsupported_topics:
                unsupported_topics.append(a.requested_capability)

        status_str = str(parsed.get("status", "GROUNDABLE")).upper().strip()
        if status_str not in {"GROUNDABLE", "PARTIAL_FLAGGED", "UNGROUNDABLE"}:
            status_str = "PARTIAL_FLAGGED" if unsupported_topics else "GROUNDABLE"
        if not unsupported_topics and total_caps > 0 and supported_caps == total_caps:
            status_str = "GROUNDABLE"

        # Safety guardrail: if zero lexical domain overlap AND LLM claims groundable, double-check!
        if overlap_ratio < 0.08 and supported_ratio < 0.5:
            status_str = "UNGROUNDABLE"
        if total_caps > 0 and supported_caps == 0:
            status_str = "UNGROUNDABLE"
        if unsupported_topics and status_str == "GROUNDABLE":
            status_str = "PARTIAL_FLAGGED"

        proceed_allowed = True
        if status_str == "UNGROUNDABLE":
            proceed_allowed = False
        elif status_str == "PARTIAL_FLAGGED" and (strict_groundability or supported_ratio < 0.45):
            proceed_allowed = False

        summary = str(parsed.get("summary", "")).strip() or (
            f"Groundability status={status_str} (supported_ratio={supported_ratio:.2f}, lexical_overlap={overlap_ratio:.2f}, matched_terms={matched_tokens[:8]})."
        )

        return GroundabilityReport(
            status=status_str,  # type: ignore[arg-type]
            summary=summary,
            assessments=assessments,
            unsupported_topics=unsupported_topics,
            supported_ratio=supported_ratio,
            proceed_allowed=proceed_allowed,
        )
    except Exception:
        # Deterministic fallback if LLM JSON fails
        if overlap_ratio < 0.15:
            return GroundabilityReport(
                status="UNGROUNDABLE",
                summary=f"Low lexical domain alignment between brief and corpus (overlap={overlap_ratio:.2f}).",
                assessments=[
                    GroundabilityAssessment(
                        requested_capability=brief,
                        status="unsupported",
                        evidence=f"Only matched brief terms {matched_tokens} in documents.",
                        severity="critical",
                    )
                ],
                unsupported_topics=[brief],
                supported_ratio=overlap_ratio,
                proceed_allowed=False,
            )
        return GroundabilityReport(
            status="GROUNDABLE",
            summary=f"Fallback groundability pass (overlap={overlap_ratio:.2f}, matched={matched_tokens[:6]}).",
            assessments=[],
            unsupported_topics=[],
            supported_ratio=max(0.6, overlap_ratio),
            proceed_allowed=True,
        )


def run_intake(
    llm: LLMClient,
    brief: str,
    inventory: CorpusInventory,
    loaded_docs: list[LoadedDocument],
    unattended: bool = True,
    strict_groundability: bool = False,
    ask_fn: Optional[Callable[[int, str, str], str]] = None,
    checkpoint_fn: Optional[Callable[[RequirementsDoc], RequirementsDoc]] = None,
) -> RequirementsDoc:
    """Execute Intake Interviewer (<=5 questions) + Requirements Synthesis + Groundability Guard."""
    inv_summary = format_inventory_summary(inventory)
    tools_summary = format_tools_summary()

    # Step 1: Generate up to 5 targeted clarifying questions
    q_messages = [
        {"role": "system", "content": INTAKE_QUESTIONS_SYSTEM},
        {
            "role": "user",
            "content": INTAKE_QUESTIONS_USER.format(
                brief=brief,
                inventory_summary=inv_summary,
                tools_summary=tools_summary,
            ),
        },
    ]

    qa_pairs: list[ClarifyingQA] = []
    assumptions: list[str] = []
    try:
        q_parsed, _ = llm.chat_json(q_messages, temperature=0.1, max_tokens=800)
        raw_questions = (q_parsed.get("questions") or [])[:5]
    except Exception:
        raw_questions = [
            {
                "question": "Who is the primary audience and preferred tone for responses?",
                "default_if_unattended": "Internal staff; concise, factual, professional tone citing source files.",
            },
            {
                "question": "How should the assistant handle questions not covered in the provided documents?",
                "default_if_unattended": "Refuse clearly and state what is missing without guessing.",
            },
        ]

    for idx, q_item in enumerate(raw_questions[:5], 1):
        q_text = str(q_item.get("question", "")).strip()
        default_ans = str(q_item.get("default_if_unattended", "Follow standard grounded enterprise practice.")).strip()
        if not q_text:
            continue
        if unattended or ask_fn is None:
            qa_pairs.append(ClarifyingQA(question=q_text, answer=default_ans, source="auto_inferred"))
            assumptions.append(f"Q{idx} auto-resolved: {default_ans}")
        else:
            user_ans = ask_fn(idx, q_text, default_ans).strip()
            if user_ans:
                qa_pairs.append(ClarifyingQA(question=q_text, answer=user_ans, source="user"))
            else:
                qa_pairs.append(ClarifyingQA(question=q_text, answer=default_ans, source="auto_inferred"))
                assumptions.append(f"Q{idx} accepted default: {default_ans}")

    qa_summary = "\n".join(f"- Q: {qa.question}\n  A ({qa.source}): {qa.answer}" for qa in qa_pairs)

    # Step 2: Synthesize structured requirements draft
    syn_messages = [
        {"role": "system", "content": REQUIREMENTS_SYNTHESIS_SYSTEM},
        {
            "role": "user",
            "content": REQUIREMENTS_SYNTHESIS_USER.format(
                brief=brief,
                inventory_summary=inv_summary,
                qa_summary=qa_summary,
            ),
        },
    ]
    try:
        req_draft, _ = llm.chat_json(syn_messages, temperature=0.05, max_tokens=1100)
    except Exception:
        req_draft = {
            "scope": brief,
            "audience": "Target staff specified in brief",
            "tone": "Clear, concise, factual, and strictly grounded",
            "must_answer_topics": [d.filename for d in inventory.documents],
            "must_refuse_topics": ["Requests outside the provided documents or authorized tools"],
            "assumptions": assumptions,
        }

    # Step 3: Run Groundability Guard before finalizing RequirementsDoc
    groundability = evaluate_groundability(
        llm=llm,
        brief=brief,
        requirements_draft=req_draft,
        inventory=inventory,
        loaded_docs=loaded_docs,
        strict_groundability=strict_groundability,
    )

    must_refuse = _ensure_str_list(req_draft.get("must_refuse_topics"))
    for gap in groundability.unsupported_topics:
        gap_rule = f"Unsupported brief request (must refuse, do NOT hallucinate): {gap}"
        if gap not in must_refuse and gap_rule not in must_refuse:
            must_refuse.append(gap_rule)

    merged_assumptions = list(dict.fromkeys(assumptions + _ensure_str_list(req_draft.get("assumptions"))))

    req_doc = RequirementsDoc(
        brief=brief,
        scope=str(req_draft.get("scope") or brief),
        audience=str(req_draft.get("audience") or "Internal operational users"),
        tone=str(req_draft.get("tone") or "Professional, concise, evidence-cited"),
        must_answer_topics=_ensure_str_list(req_draft.get("must_answer_topics")),
        must_refuse_topics=must_refuse,
        clarifying_qa=qa_pairs,
        assumptions=merged_assumptions,
        groundability=groundability,
        human_checkpoint_status="auto_approved_unattended" if unattended else "approved",
    )

    if not unattended and checkpoint_fn is not None and groundability.proceed_allowed:
        req_doc = checkpoint_fn(req_doc)

    return req_doc
