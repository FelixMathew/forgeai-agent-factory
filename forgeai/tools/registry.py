"""Tool Registry, strict attachment gate, and sandboxed tool dispatcher."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from forgeai.llm.client import LLMClient
from forgeai.schemas.models import CorpusInventory, RequirementsDoc, ToolJustification
from forgeai.tools.calculator import run_calculator
from forgeai.tools.csv_lookup import run_csv_lookup
from forgeai.tools.current_date import run_current_date
from forgeai.tools.weather_api import run_open_meteo


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters_schema: dict[str, str]
    when_to_use: str
    when_not_to_use: str
    executor: Callable[..., dict[str, Any]]
    requires_csv: bool = False
    keyword_signals: list[str] = field(default_factory=list)


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "csv_lookup": ToolSpec(
        name="csv_lookup",
        description=(
            "Query, filter, sort, or aggregate tabular CSV files in the document folder "
            "(exact filtering on columns, numeric comparisons like '<50', count/sum/avg/min/max)."
        ),
        parameters_schema={
            "filename": "optional CSV filename (auto-selected if only one CSV exists)",
            "filter_column": "optional exact column name to filter",
            "filter_value": "optional match substring or numeric condition like '>=100'",
            "query": "optional free-text keywords across row values",
            "sort_by": "optional column name to sort by",
            "descending": "optional boolean (default false)",
            "aggregate": "optional one of: count, sum, avg, min, max",
            "agg_column": "optional numeric column for sum/avg/min/max",
            "limit": "optional max rows to return (1-25, default 10)",
        },
        when_to_use="Document folder contains CSV files and the brief requires looking up, filtering, comparing, or aggregating tabular rows.",
        when_not_to_use="Document folder has NO CSV files (e.g. only PDFs/Markdown/TXT).",
        executor=run_csv_lookup,
        requires_csv=True,
        keyword_signals=["csv", "catalogue", "catalog", "inventory", "price", "sku", "part", "table", "lookup", "stock", "list"],
    ),
    "calculator": ToolSpec(
        name="calculator",
        description="Safe deterministic math calculator for totals, unit pricing, discounts, percentages, taxes, and arithmetic.",
        parameters_schema={"expression": "arithmetic expression, e.g. '(1250 * 4) * 0.9'"},
        when_to_use="The brief/documents involve multi-item totals, discounts, budgets, cost estimates, allowances, percentages, or numeric calculations.",
        when_not_to_use="Purely qualitative policy/rule Q&A with no arithmetic calculations required.",
        executor=run_calculator,
        requires_csv=False,
        keyword_signals=["calculate", "calculation", "total", "cost", "price", "discount", "budget", "sum", "margin", "quote", "procurement", "reimbursement", "allowance", "percentage", "formula", "quantity"],
    ),
    "open_meteo": ToolSpec(
        name="open_meteo",
        description="Keyless public Open-Meteo HTTP API returning live weather and multi-day forecast (temperature, wind, rain) for any city, port, or coordinates.",
        parameters_schema={
            "location": "city or port name, e.g. 'Rotterdam' or 'Singapore'",
            "latitude": "optional decimal latitude",
            "longitude": "optional decimal longitude",
            "forecast_days": "optional integer 1-7 (default 3)",
        },
        when_to_use="The brief explicitly asks for live/forecast weather, wind, temperature, sea/port weather, or meteorological conditions.",
        when_not_to_use="Brief is about HR, internal policies, procurement catalogues, or static documents unrelated to weather.",
        executor=run_open_meteo,
        requires_csv=False,
        keyword_signals=["weather", "forecast", "wind", "temperature", "rain", "precipitation", "storm", "meteo", "climate", "typhoon", "cyclone", "sea state"],
    ),
    "current_date": ToolSpec(
        name="current_date",
        description="Returns today's exact ISO date, weekday, and calculates future/past dates given an integer day offset.",
        parameters_schema={"offset_days": "optional integer days from today (e.g. 14 for +14 days, -7 for 7 days ago)"},
        when_to_use="The brief explicitly asks for current date awareness, live ETA/delivery date calculation from today, deadline checks relative to today, or current-date validity.",
        when_not_to_use="Static Q&A where questions don't depend on today's calendar date.",
        executor=run_current_date,
        requires_csv=False,
        keyword_signals=["today", "current date", "as of today", "eta", "arrival date", "delivery date", "days from now", "from today"],
    ),
}


def execute_tool(
    tool_name: str,
    arguments: dict[str, Any],
    allowed_tools: list[str],
    docs_dir: str | Path,
) -> dict[str, Any]:
    """Execute a tool ONLY if it is explicitly present in allowed_tools."""
    if tool_name not in allowed_tools:
        return {
            "ok": False,
            "error": f"Security/Contract block: tool '{tool_name}' is not authorized for this agent (allowed={allowed_tools}).",
        }
    spec = TOOL_REGISTRY.get(tool_name)
    if spec is None:
        return {"ok": False, "error": f"Unknown tool '{tool_name}'."}

    import inspect

    args = dict(arguments or {})
    if tool_name == "csv_lookup":
        if "ascending" in args and "descending" not in args:
            args["descending"] = not bool(args.pop("ascending"))
        args["docs_dir"] = docs_dir
    elif tool_name == "calculator":
        if "expr" in args and "expression" not in args:
            args["expression"] = args.pop("expr")

    sig = inspect.signature(spec.executor)
    has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
    if not has_varkw:
        args = {k: v for k, v in args.items() if k in sig.parameters}

    try:
        return spec.executor(**args)
    except Exception as exc:
        return {"ok": False, "error": f"Tool execution error ({tool_name}): {exc}"}


def _has_keyword_signal(text: str, signals: list[str]) -> list[str]:
    lower = text.lower()
    hits = []
    for sig in signals:
        if re.search(rf"\b{re.escape(sig)}\b", lower):
            hits.append(sig)
    return hits


def select_tools_for_agent(
    llm: LLMClient,
    brief: str,
    requirements: RequirementsDoc,
    inventory: CorpusInventory,
) -> tuple[list[str], list[ToolJustification]]:
    """Select ONLY the tools needed by the brief/requirements, guarded against tool bloat."""
    registry_desc = [
        {
            "name": spec.name,
            "description": spec.description,
            "when_to_use": spec.when_to_use,
            "when_not_to_use": spec.when_not_to_use,
        }
        for spec in TOOL_REGISTRY.values()
    ]

    context_payload = {
        "brief": brief,
        "scope": requirements.scope,
        "must_answer_topics": requirements.must_answer_topics,
        "must_refuse_topics": requirements.must_refuse_topics,
        "file_types": inventory.file_types,
        "csv_schemas": inventory.csv_schemas,
        "document_names": [d.filename for d in inventory.documents],
        "available_tools": registry_desc,
    }

    messages = [
        {
            "role": "system",
            "content": (
                "You are ForgeAI's strict Tool Selector. Attach ONLY tools genuinely required to fulfill the brief "
                "and must_answer_topics. Attaching an unneeded tool (e.g. weather tool for HR policies) is a severe defect. "
                "Return JSON with key 'decisions': a list of objects, one per tool in available_tools, each with: "
                "{'tool_name': str, 'attach': bool, 'reason': str, 'evidence': str}."
            ),
        },
        {
            "role": "user",
            "content": f"Evaluate tool attachment strictly from this context:\n{json.dumps(context_payload, indent=2)}",
        },
    ]

    llm_decisions: dict[str, dict[str, Any]] = {}
    try:
        parsed, _ = llm.chat_json(messages, temperature=0.0, max_tokens=900)
        for item in parsed.get("decisions", []):
            name = str(item.get("tool_name", "")).strip()
            if name in TOOL_REGISTRY:
                llm_decisions[name] = item
    except Exception:
        # Safe deterministic fallback if small model fails JSON
        llm_decisions = {}

    brief_scope_text = f"{brief} {requirements.scope}"
    combined_req_text = " ".join(
        [
            brief,
            requirements.scope,
            " ".join(requirements.must_answer_topics),
            " ".join(qa.question + " " + qa.answer for qa in requirements.clarifying_qa),
        ]
    )

    has_csv = bool(inventory.csv_schemas)
    attached: list[str] = []
    audit: list[ToolJustification] = []

    for name, spec in TOOL_REGISTRY.items():
        dec = llm_decisions.get(name, {})
        llm_wants = bool(dec.get("attach", False))
        llm_reason = str(dec.get("reason", "")).strip()
        llm_evidence = str(dec.get("evidence", "")).strip()
        neg_reason = f"{llm_reason} {llm_evidence}".lower()
        if any(p in neg_reason for p in ("not needed", "not suitable", "does not involve", "none of these tools", "no arithmetic")):
            llm_wants = False
        hits = _has_keyword_signal(combined_req_text, spec.keyword_signals)
        brief_hits = _has_keyword_signal(brief_scope_text, spec.keyword_signals)

        # Deterministic Capability & Defect Guard
        if name == "csv_lookup":
            if not has_csv:
                audit.append(
                    ToolJustification(
                        tool_name=name,
                        attached=False,
                        reason="Blocked by Capability Guard: document folder contains no CSV files.",
                        evidence_from_brief_or_docs=f"file_types={inventory.file_types}",
                    )
                )
                continue
            # CSV files exist in the corpus, so always attach csv_lookup for exact row queries
            final_attach = True
            reason = llm_reason or f"CSV files detected ({list(inventory.csv_schemas.keys())}); structured row lookup needed."
        elif name == "open_meteo":
            # Never attach weather tool unless explicit meteorological signal exists in brief/scope
            if not brief_hits:
                audit.append(
                    ToolJustification(
                        tool_name=name,
                        attached=False,
                        reason=(
                            "Rejected by Tool Defect Guard: no weather/meteorological requirement found in brief or scope."
                            + (f" (Overrode LLM suggestion: {llm_reason})" if llm_wants else "")
                        ),
                        evidence_from_brief_or_docs="0 weather keyword signals in brief/scope.",
                    )
                )
                continue
            final_attach = True
            reason = llm_reason or f"Explicit weather signals detected in brief/scope: {brief_hits}."
        elif name == "current_date":
            # Require explicit live-date signal in brief/scope; never force when brief doesn't ask for today's date
            if not brief_hits:
                audit.append(
                    ToolJustification(
                        tool_name=name,
                        attached=False,
                        reason=(
                            "Rejected by Tool Defect Guard: brief/scope do not ask for today's date, live ETAs, or current-date calculations."
                            + (f" (Overrode LLM suggestion: {llm_reason})" if llm_wants else "")
                        ),
                        evidence_from_brief_or_docs="0 current-date/ETA signals in brief/scope.",
                    )
                )
                continue
            final_attach = True
            reason = llm_reason or f"Live date/ETA signals detected in brief/scope: {brief_hits}."
        elif name == "calculator":
            calc_strong_signals = [
                h for h in brief_hits if h in {"calculate", "calculation", "total", "cost", "price", "discount", "budget", "quote", "procurement", "margin", "formula"}
            ]
            if not calc_strong_signals and not (llm_wants and has_csv):
                audit.append(
                    ToolJustification(
                        tool_name=name,
                        attached=False,
                        reason=llm_reason or "Rejected by Tool Defect Guard: brief/scope do not require arithmetic or quote calculations.",
                        evidence_from_brief_or_docs=f"brief_calc_signals={calc_strong_signals}, has_csv={has_csv}",
                    )
                )
                continue
            final_attach = True
            reason = llm_reason or f"Numeric/pricing calculation signals detected: {calc_strong_signals or ['CSV numeric pricing']}."
        else:
            final_attach = llm_wants
            reason = llm_reason or "Evaluated by selector."

        if final_attach:
            attached.append(name)
        audit.append(
            ToolJustification(
                tool_name=name,
                attached=final_attach,
                reason=reason,
                evidence_from_brief_or_docs=llm_evidence or f"signals={hits}",
            )
        )

    return attached, audit
