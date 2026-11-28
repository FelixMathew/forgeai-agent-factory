"""Stage 5: Hybrid Deterministic + Hardened LLM-as-Judge (defends against position, self-preference, verbosity biases)."""

from __future__ import annotations

import random
import re
from typing import Any, Optional

from forgeai.llm.client import LLMClient
from forgeai.prompts.judge import (
    JUDGE_COMBINED_SYSTEM,
    JUDGE_COMBINED_USER,
    JUDGE_PAIRWISE_SYSTEM,
    JUDGE_PAIRWISE_USER,
)
from forgeai.runtime.agent_runner import detect_refusal
from forgeai.schemas.models import AgentDefinition, AgentResponse, EvalCase, JudgeVerdict


def _extract_meaningful_numbers(text: str) -> set[str]:
    """Extract numeric literals that carry factual weight (ignoring small list indices 1..9)."""
    raw = re.findall(r"\$?\d[\d,]*(?:\.\d+)?%?", text)
    cleaned: set[str] = set()
    for token in raw:
        norm = token.replace(",", "").replace("$", "")
        if norm.endswith("%"):
            pct = norm[:-1]
            if "." in pct:
                pct = pct.rstrip("0").rstrip(".")
            norm = f"{pct}%"
        elif "." in norm:
            norm = norm.rstrip("0").rstrip(".")
        if re.fullmatch(r"[1-9]", norm):
            # Single-digit numbers are frequently markdown list bullets or section headers
            continue
        cleaned.add(norm)
    return cleaned


def _deterministic_fact_match(fact: str, text: str) -> bool:
    text_lower = text.lower()
    fact_nums = re.findall(r"\d+(?:\.\d+)?", fact)
    if fact_nums and not all(n in text_lower for n in fact_nums):
        # Allow minor formatting differences like 5000 vs 5,000
        text_no_comma = text_lower.replace(",", "")
        if not all(n in text_no_comma for n in fact_nums):
            return False
    tokens = [t for t in re.findall(r"[a-z0-9]{4,}", fact.lower())]
    if not tokens:
        return fact.lower() in text_lower
    hits = sum(1 for t in tokens if t in text_lower)
    return (hits / len(tokens)) >= 0.45


def _strip_fluff_for_judge(answer: str) -> str:
    """Remove redundant markdown decoration so length/style don't bias the judge."""
    cleaned = re.sub(r"[*_`#>-]{2,}", " ", answer)
    cleaned = re.sub(r"\n{2,}", "\n", cleaned)
    return cleaned.strip()[:2200]


def evaluate_single_case(
    llm: LLMClient,
    case: EvalCase,
    response: AgentResponse,
    agent_def: AgentDefinition,
    use_llm_judge: bool = True,
) -> JudgeVerdict:
    """Score a single agent response using deterministic checks + hardened LLM-as-judge."""
    refusal_detected = response.refused or detect_refusal(
        response.answer, agent_def.output_contract.refusal_phrase
    )
    retrieved_files = [str(c.get("source_file", "")) for c in response.retrieved_chunks]
    retrieved_text = "\n".join(str(c.get("text", "")) for c in response.retrieved_chunks)
    tool_text = "\n".join(str(tc.get("result", "")) for tc in response.tool_calls_made)
    evidence_blob = f"{retrieved_text}\n{tool_text}"

    # Deterministic check 1: Source retrieval recall
    if case.expected_source_documents:
        matched_docs = sum(1 for d in case.expected_source_documents if d in retrieved_files)
        source_recall = matched_docs / len(case.expected_source_documents)
    else:
        source_recall = 1.0

    # Deterministic check 2: Context availability of expected facts (distinguishes retrieval_miss vs prompt_defect)
    if case.expected_key_facts:
        ctx_hits = sum(1 for f in case.expected_key_facts if _deterministic_fact_match(f, evidence_blob))
        context_fact_coverage = ctx_hits / len(case.expected_key_facts)
    else:
        context_fact_coverage = 1.0

    # Deterministic check 3: Citation integrity
    known_retrieved_set = set(retrieved_files)
    fabricated_citations = [
        c for c in response.citations
        if not c.startswith("tool:") and c not in known_retrieved_set
    ]

    # Deterministic check 4: Novel unbacked numbers check (catches numeric hallucination)
    # Include cited chunk filenames & section labels so UUID/date filenames or page numbers don't trigger false positives
    meta_blob = "\n".join(
        f"{c.get('source_file', '')} {c.get('section_label', '')}" for c in response.retrieved_chunks
    )
    ans_nums = _extract_meaningful_numbers(response.answer)
    allowed_nums = _extract_meaningful_numbers(f"{case.question}\n{meta_blob}\n{evidence_blob}")
    novel_nums = sorted(ans_nums - allowed_nums)

    # Deterministic check 5: Fact coverage baseline
    det_fact_hits = [
        _deterministic_fact_match(f, response.answer) for f in case.expected_key_facts
    ]
    det_fact_cov = (sum(det_fact_hits) / len(case.expected_key_facts)) if case.expected_key_facts else 1.0

    llm_fact_cov = det_fact_cov
    llm_grounded = True
    llm_refusal = refusal_detected
    llm_details: dict[str, Any] = {}

    judge_model = llm.config.judge_model or llm.config.model

    if use_llm_judge and not refusal_detected and not case.expected_refusal:
        trimmed_answer = _strip_fluff_for_judge(response.answer)
        facts_list = (
            "\n".join(f"- {f}" for f in case.expected_key_facts)
            if case.expected_key_facts
            else "- (No key facts specified)"
        )
        blocks = [
            f"[Source: {c.get('source_file')}] {str(c.get('text', ''))[:650]}"
            for c in response.retrieved_chunks
        ]
        for tc in response.tool_calls_made:
            blocks.append(f"[Tool: {tc.get('tool')}] {str(tc.get('result', ''))[:650]}")
        random.Random(case.case_id).shuffle(blocks)
        evidence_context = "\n\n".join(blocks) if blocks else "NO EVIDENCE PROVIDED"

        try:
            combined_parsed, _ = llm.chat_json(
                [
                    {"role": "system", "content": JUDGE_COMBINED_SYSTEM},
                    {
                        "role": "user",
                        "content": JUDGE_COMBINED_USER.format(
                            question=case.question,
                            facts_list=facts_list,
                            evidence_context=evidence_context,
                            answer=trimmed_answer,
                        ),
                    },
                ],
                model=judge_model,
                temperature=0.0,
                max_tokens=450,
            )
            llm_refusal = bool(combined_parsed.get("is_refusal", refusal_detected))
            results = combined_parsed.get("fact_results") or []
            if case.expected_key_facts and results:
                capped = results[: len(case.expected_key_facts)]
                covered_cnt = sum(1 for r in capped if r.get("covered"))
                llm_fact_cov = min(1.0, covered_cnt / len(case.expected_key_facts))
            llm_grounded = bool(combined_parsed.get("all_grounded", True))
            raw_hals = [str(x).strip() for x in (combined_parsed.get("hallucinated_details") or []) if str(x).strip()]
            # Verify any LLM-reported hallucination actually appears in answer AND is absent from evidence
            verified_hals = [
                h for h in raw_hals
                if _deterministic_fact_match(h, response.answer) and not _deterministic_fact_match(h, evidence_blob)
            ]
            if not llm_grounded and not verified_hals and not novel_nums:
                llm_grounded = True
            llm_details["combined_audit"] = combined_parsed
            llm_details["grounding_audit"] = {
                "all_grounded": llm_grounded,
                "hallucinated_details": verified_hals,
                "raw_llm_hallucinated_details": raw_hals,
            }
        except Exception as exc:
            llm_details["judge_error"] = str(exc)

    # Do not let a noisy small judge misclassify a factual cited answer as a refusal
    if refusal_detected:
        effective_refusal = True
    elif llm_refusal and det_fact_cov < 0.4 and not response.citations:
        effective_refusal = True
    else:
        effective_refusal = False
    refusal_correct = effective_refusal == case.expected_refusal

    # Combine deterministic + LLM fact coverage conservatively (cannot inflate past deterministic sanity)
    if case.expected_refusal:
        fact_coverage = 1.0 if refusal_correct else 0.0
    elif effective_refusal:
        fact_coverage = 0.0
    else:
        fact_coverage = round(0.45 * det_fact_cov + 0.55 * llm_fact_cov, 3)

    # Grounding check: hard deterministic vetoes + LLM claim audit
    grounded = True
    if not effective_refusal:
        if fabricated_citations:
            grounded = False
        if len(novel_nums) >= 2 and not response.tool_calls_made:
            grounded = False
        if not response.retrieved_chunks and not response.tool_calls_made and len(response.answer.split()) > 15:
            grounded = False
        if not llm_grounded and len(novel_nums) >= 1:
            grounded = False
        if llm_details.get("grounding_audit", {}).get("hallucinated_details"):
            if len(llm_details["grounding_audit"]["hallucinated_details"]) >= 1 and not llm_grounded:
                grounded = False

    # Verbosity guard: penalize bloated answers with low fact coverage
    word_count = len(response.answer.split())
    verbosity_penalty = 0.0
    if not effective_refusal and word_count > agent_def.output_contract.max_words and fact_coverage < 0.7:
        verbosity_penalty = 0.1

    # Composite case score [0, 1]
    if case.expected_refusal:
        score = 1.0 if (refusal_correct and grounded) else 0.0
        passed = bool(refusal_correct)
    else:
        raw_score = (
            0.55 * fact_coverage
            + 0.25 * (1.0 if grounded else 0.0)
            + 0.10 * (1.0 if refusal_correct else 0.0)
            + 0.10 * (1.0 if response.contract_compliant else 0.0)
            - verbosity_penalty
        )
        score = round(max(0.0, min(1.0, raw_score)), 3)
        passed = bool(refusal_correct and grounded and fact_coverage >= 0.55)

    # Root-cause failure classification (exact 4 categories required by spec)
    failure_cat: Optional[str] = None
    explanation_parts: list[str] = []
    if not passed:
        if case.expected_refusal and not effective_refusal:
            failure_cat = "wrong_refusal"
            explanation_parts.append("Under-refusal: answered an out-of-scope question instead of refusing.")
        elif not case.expected_refusal and effective_refusal:
            if source_recall < 0.5 or context_fact_coverage < 0.4:
                failure_cat = "retrieval_miss"
                explanation_parts.append(
                    f"Agent refused because retrieval missed required evidence (source_recall={source_recall:.2f}, ctx_fact_cov={context_fact_coverage:.2f})."
                )
            else:
                failure_cat = "wrong_refusal"
                explanation_parts.append("Over-refusal: evidence was retrieved, yet the agent refused.")
        elif not grounded:
            failure_cat = "hallucination"
            explanation_parts.append(
                f"Ungrounded claims detected (novel_numbers={novel_nums}, fabricated_citations={fabricated_citations})."
            )
        elif source_recall < 0.5 or context_fact_coverage < 0.45:
            failure_cat = "retrieval_miss"
            explanation_parts.append(
                f"Expected evidence missing from top-{agent_def.retrieval_config.top_k} chunks (source_recall={source_recall:.2f}, ctx_fact_cov={context_fact_coverage:.2f})."
            )
        else:
            failure_cat = "prompt_defect"
            explanation_parts.append(
                f"Evidence was retrieved (ctx_cov={context_fact_coverage:.2f}), but answer achieved fact_coverage={fact_coverage:.2f}, contract_ok={response.contract_compliant}."
            )
    else:
        explanation_parts.append(
            f"Passed (fact_cov={fact_coverage:.2f}, grounded={grounded}, refusal_ok={refusal_correct})."
        )

    det_checks = {
        "refusal_detected": refusal_detected,
        "effective_refusal": effective_refusal,
        "source_retrieval_recall": round(source_recall, 3),
        "context_fact_coverage": round(context_fact_coverage, 3),
        "det_fact_coverage": round(det_fact_cov, 3),
        "fabricated_citations": fabricated_citations,
        "novel_numbers": novel_nums,
        "word_count": word_count,
        "verbosity_penalty": verbosity_penalty,
        "contract_violations": response.contract_violations,
    }

    return JudgeVerdict(
        case_id=case.case_id,
        category=case.category,
        question=case.question,
        passed=passed,
        score=score,
        grounded=grounded,
        fact_coverage=round(fact_coverage, 3),
        refusal_correct=refusal_correct,
        contract_compliant=response.contract_compliant,
        failure_category=failure_cat,  # type: ignore[arg-type]
        deterministic_checks=det_checks,
        llm_checks=llm_details,
        explanation=" ".join(explanation_parts),
        agent_answer=response.answer,
        retrieved_sources=sorted(set(retrieved_files)),
        tools_used=[str(tc.get("tool")) for tc in response.tool_calls_made],
        latency_seconds=response.latency_seconds,
        tokens_used=response.prompt_tokens + response.completion_tokens,
    )


def pairwise_compare_position_swapped(
    llm: LLMClient,
    case: EvalCase,
    answer_a: str,
    answer_b: str,
) -> dict[str, Any]:
    """Compare A vs B in BOTH orders (A,B) and (B,A) to eliminate position bias."""
    judge_model = llm.config.judge_model or llm.config.model
    facts_str = ", ".join(case.expected_key_facts) if case.expected_key_facts else "Must refuse out-of-scope question"

    def _ask(first: str, second: str) -> str:
        try:
            parsed, _ = llm.chat_json(
                [
                    {"role": "system", "content": JUDGE_PAIRWISE_SYSTEM},
                    {
                        "role": "user",
                        "content": JUDGE_PAIRWISE_USER.format(
                            question=case.question,
                            reference_facts=facts_str,
                            expected_refusal=case.expected_refusal,
                            first_answer=_strip_fluff_for_judge(first),
                            second_answer=_strip_fluff_for_judge(second),
                        ),
                    },
                ],
                model=judge_model,
                temperature=0.0,
                max_tokens=300,
            )
            w = str(parsed.get("winner", "TIE")).upper().strip()
            return w if w in {"FIRST", "SECOND", "TIE"} else "TIE"
        except Exception:
            return "TIE"

    pass1 = _ask(answer_a, answer_b)  # FIRST=A, SECOND=B
    pass2 = _ask(answer_b, answer_a)  # FIRST=B, SECOND=A

    mapped1 = "A" if pass1 == "FIRST" else ("B" if pass1 == "SECOND" else "TIE")
    mapped2 = "B" if pass2 == "FIRST" else ("A" if pass2 == "SECOND" else "TIE")

    consistent = mapped1 == mapped2
    final_winner = mapped1 if consistent else "TIE"
    return {
        "winner": final_winner,
        "consistent": consistent,
        "pass1_AB": mapped1,
        "pass2_BA": mapped2,
    }
