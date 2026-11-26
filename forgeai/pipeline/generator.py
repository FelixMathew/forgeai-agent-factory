"""Stage 3: Declarative Agent Generator + Prompt Tournament Candidates."""

from __future__ import annotations

import json
import re
import uuid

from forgeai.llm.client import LLMClient
from forgeai.pipeline.intake import format_inventory_summary
from forgeai.prompts.generator import (
    AGENT_GENERATOR_SYSTEM,
    AGENT_GENERATOR_USER,
    CANDIDATE_PROMPTS_SYSTEM,
    CANDIDATE_PROMPTS_USER,
)
from forgeai.schemas.models import (
    AgentDefinition,
    CorpusInventory,
    OutputContract,
    RequirementsDoc,
    RetrievalConfig,
)
from forgeai.tools.registry import select_tools_for_agent


def _sanitize_agent_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    short_uid = uuid.uuid4().hex[:6]
    return f"{slug[:28] or 'forge-agent'}-{short_uid}"


def _clamp_int(val: object, low: int, high: int, default: int) -> int:
    try:
        return max(low, min(high, int(val)))  # type: ignore[arg-type]
    except Exception:
        return default


def _clamp_float(val: object, low: float, high: float, default: float) -> float:
    try:
        return round(max(low, min(high, float(val))), 4)  # type: ignore[arg-type]
    except Exception:
        return default


def generate_agent_definition(
    llm: LLMClient,
    requirements: RequirementsDoc,
    inventory: CorpusInventory,
) -> AgentDefinition:
    """Produce a complete declarative AgentDefinition from verified RequirementsDoc + Corpus."""
    attached_tools, tool_audit = select_tools_for_agent(
        llm=llm,
        brief=requirements.brief,
        requirements=requirements,
        inventory=inventory,
    )

    inv_summary = format_inventory_summary(inventory)
    req_json = requirements.model_dump_json(indent=2)

    messages = [
        {"role": "system", "content": AGENT_GENERATOR_SYSTEM},
        {
            "role": "user",
            "content": AGENT_GENERATOR_USER.format(
                brief=requirements.brief,
                requirements_json=req_json,
                authorized_tools=json.dumps(attached_tools),
                inventory_summary=inv_summary,
            ),
        },
    ]

    try:
        parsed, _ = llm.chat_json(messages, temperature=0.1, max_tokens=1300)
    except Exception:
        parsed = {}

    name = str(parsed.get("name") or "ForgeAI Grounded Assistant").strip()
    refusal_phrase = str(
        parsed.get("refusal_phrase")
        or "I cannot answer this based on the provided documents and authorized tools."
    ).strip()

    default_prompt = (
        f"You are {name}.\n"
        f"Scope: {requirements.scope}\n"
        f"Audience: {requirements.audience}\n"
        f"Tone: {requirements.tone}\n\n"
        f"Must-Answer Topics: {', '.join(requirements.must_answer_topics)}\n"
        f"Must-Refuse Topics: {', '.join(requirements.must_refuse_topics)}\n\n"
        "STRICT RULES:\n"
        "1. Answer ONLY using facts explicitly present in the Retrieved Document Excerpts or authorized Tool Results.\n"
        "2. Always cite the exact source filename (e.g. filename.pdf / filename.csv) for every claim.\n"
        "3. Never guess, extrapolate, or invent numbers, policy rules, or part details.\n"
        f"4. If the evidence does not cover the question or it falls under Must-Refuse Topics, refuse clearly starting with: \"{refusal_phrase}\""
    )
    sys_prompt = str(parsed.get("system_prompt") or default_prompt).strip()

    # Safety scrub: ensure no unauthorized tool name was accidentally recommended in system prompt
    for forbidden_tool in ("open_meteo", "csv_lookup", "calculator", "current_date"):
        if forbidden_tool not in attached_tools and forbidden_tool in sys_prompt:
            sys_prompt += f"\nNote: Tool '{forbidden_tool}' is NOT available; never attempt to call it."

    chunk_strategy = str(parsed.get("chunk_strategy") or "paragraph").strip()
    if chunk_strategy not in {"paragraph", "sentence", "fixed_chars"}:
        chunk_strategy = "paragraph"

    retrieval_cfg = RetrievalConfig(
        chunk_size=_clamp_int(parsed.get("chunk_size"), 350, 1100, 650),
        chunk_overlap=_clamp_int(parsed.get("chunk_overlap"), 50, 250, 120),
        chunk_strategy=chunk_strategy,  # type: ignore[arg-type]
        top_k=_clamp_int(parsed.get("top_k"), 3, 9, 5 if inventory.total_files <= 3 else 6),
        hybrid_alpha=_clamp_float(parsed.get("hybrid_alpha"), 0.15, 0.85, 0.45 if inventory.csv_schemas else 0.55),
        score_threshold=_clamp_float(parsed.get("score_threshold"), 0.02, 0.25, 0.06),
        query_expansion=bool(parsed.get("query_expansion", False)),
    )

    req_sections = parsed.get("required_sections")
    if not isinstance(req_sections, list) or not req_sections:
        req_sections = ["Answer", "Sources"]

    output_contract = OutputContract(
        format="structured_markdown",
        require_citations=True,
        require_explicit_refusal=True,
        refusal_phrase=refusal_phrase,
        required_sections=[str(s) for s in req_sections[:4]],
        max_words=_clamp_int(parsed.get("max_words"), 150, 600, 320),
    )

    return AgentDefinition(
        agent_id=_sanitize_agent_id(name),
        name=name,
        version="0.1.0",
        brief=requirements.brief,
        system_prompt=sys_prompt,
        retrieval_config=retrieval_cfg,
        tools=attached_tools,
        tool_audit=tool_audit,
        output_contract=output_contract,
        temperature=0.1,
        max_tool_steps=4,
        docs_dir=inventory.docs_dir,
        prompt_strategy_name="initial_synthesized",
    )


def generate_prompt_candidates(
    llm: LLMClient,
    base_agent: AgentDefinition,
    requirements: RequirementsDoc,
) -> list[tuple[str, str]]:
    """Generate 3 distinct prompt strategies for the Prompt Tournament stretch goal."""
    if base_agent.tools:
        tool_policy_instruction = (
            f"Instruct the agent to USE its authorized tools {base_agent.tools} via TOOL_CALL whenever "
            "performing CSV lookups or arithmetic/total-quote calculations instead of estimating mentally."
        )
    else:
        tool_policy_instruction = "Authorized Tools is empty []: do NOT mention calling tools anywhere in the system prompt."

    messages = [
        {"role": "system", "content": CANDIDATE_PROMPTS_SYSTEM},
        {
            "role": "user",
            "content": CANDIDATE_PROMPTS_USER.format(
                agent_name=base_agent.name,
                scope=requirements.scope,
                audience=requirements.audience,
                tone=requirements.tone,
                must_answer=json.dumps(requirements.must_answer_topics),
                must_refuse=json.dumps(requirements.must_refuse_topics),
                authorized_tools=json.dumps(base_agent.tools),
                tool_policy_instruction=tool_policy_instruction,
                required_sections=json.dumps(base_agent.output_contract.required_sections),
                refusal_phrase=base_agent.output_contract.refusal_phrase,
                max_words=base_agent.output_contract.max_words,
            ),
        },
    ]

    candidates: list[tuple[str, str]] = [("initial_synthesized", base_agent.system_prompt)]
    try:
        parsed, _ = llm.chat_json(messages, temperature=0.25, max_tokens=1500)
        for item in parsed.get("candidates", []):
            sname = str(item.get("strategy_name", "")).strip()
            sprompt = str(item.get("system_prompt", "")).strip()
            if not base_agent.tools and "provided tools" in sprompt.lower():
                sprompt = re.sub(r"[^.]*\bprovided tools\b[^.]*\.", "", sprompt, flags=re.IGNORECASE).strip()
            if base_agent.tools and "do not mention tools" in sprompt.lower():
                sprompt = re.sub(r"[^.]*\bdo not mention tools\b[^.]*\.", "", sprompt, flags=re.IGNORECASE).strip()
            if sname and len(sprompt) > 60:
                candidates.append((sname, sprompt))
    except Exception:
        # Deterministic alternative strategy if LLM JSON fails
        candidates.append(
            (
                "strict_extractive_fallback",
                base_agent.system_prompt
                + "\n\nEXTRACTIVE ENFORCEMENT: Quote exact numbers, dates, and policy clauses verbatim from Retrieved Document Excerpts before summarizing.",
            )
        )

    # Keep max 3 distinct candidates
    deduped: list[tuple[str, str]] = []
    seen_names: set[str] = set()
    for sname, sprompt in candidates:
        if sname not in seen_names:
            seen_names.add(sname)
            deduped.append((sname, sprompt))
    return deduped[:3]
