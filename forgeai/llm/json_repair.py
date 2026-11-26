"""Robust JSON extraction and repair utilities for small/imperfect LLM outputs."""

from __future__ import annotations

import ast
import json
import re
from typing import Any


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json|JSON)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        return fence_match.group(1).strip()
    cleaned = re.sub(r"^```(?:json|JSON)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_balanced_json(text: str) -> str:
    """Find the outermost JSON object or array by scanning balanced braces/brackets."""
    start_obj = text.find("{")
    start_arr = text.find("[")
    if start_obj == -1 and start_arr == -1:
        return text

    if start_obj == -1:
        start = start_arr
    elif start_arr == -1:
        start = start_obj
    else:
        start = min(start_obj, start_arr)

    open_ch = text[start]
    close_ch = "}" if open_ch == "{" else "]"
    depth = 0
    in_string = False
    escaped = False

    for idx in range(start, len(text)):
        ch = text[idx]
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_string:
            escaped = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]

    # Truncated output fallback: append missing closing delimiters.
    candidate = text[start:]
    stack: list[str] = []
    in_str = False
    esc = False
    for ch in candidate:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            stack.append("}")
        elif ch == "[":
            stack.append("]")
        elif ch in ("}", "]") and stack and stack[-1] == ch:
            stack.pop()
    if in_str:
        candidate += '"'
    candidate += "".join(reversed(stack))
    return candidate


def _cleanup_json_syntax(candidate: str) -> str:
    # Remove trailing commas before } or ]
    cleaned = re.sub(r",(\s*[}\]])", r"\1", candidate)
    # Remove JS-style // line comments outside strings
    cleaned = re.sub(r"(?m)^\s*//.*$", "", cleaned)
    # Replace smart quotes
    cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")
    return cleaned.strip()


def extract_and_repair_json(raw_text: str) -> Any:
    """Extract and parse JSON from noisy or slightly malformed LLM text."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Empty response text cannot be parsed as JSON.")

    stripped = _strip_code_fences(raw_text)
    candidates = [stripped, _extract_balanced_json(stripped)]

    last_error: Exception | None = None
    for cand in candidates:
        for variant in (cand, _cleanup_json_syntax(cand)):
            try:
                return json.loads(variant)
            except json.JSONDecodeError as exc:
                last_error = exc

            # Attempt Python literal evaluation for single-quoted dicts or True/False/None
            try:
                lit = ast.literal_eval(variant)
                if isinstance(lit, (dict, list)):
                    return json.loads(json.dumps(lit))
            except Exception:
                pass

    raise ValueError(f"Failed to parse JSON from model output: {last_error}")
